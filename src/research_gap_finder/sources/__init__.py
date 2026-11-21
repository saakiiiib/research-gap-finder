"""Unified multi-source paper fetcher (OpenAlex, arXiv, Crossref, Europe PMC, Semantic Scholar)."""

from __future__ import annotations

import inspect
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from ..models import Paper, SearchRunRecord
from ..normalize import normalize_scientific_text
from .arxiv import fetch_arxiv_id, search_arxiv
from .base import SourceFetchError, deduplicate_papers, download_pdf, normalize_arxiv_id, normalize_doi
from .crossref import fetch_crossref_doi, search_crossref
from .europepmc import search_europepmc
from .openalex import fetch_openalex_doi, search_openalex
from .semantic_scholar import search_semantic_scholar

SOURCE_REGISTRY: dict[str, Callable[..., list[Paper]]] = {
    "openalex": search_openalex,
    "arxiv": search_arxiv,
    "crossref": search_crossref,
    "europepmc": search_europepmc,
    "s2": search_semantic_scholar,
}

DEFAULT_SOURCES = ["openalex", "arxiv", "crossref"]


def _filter_papers(
    papers: list[Paper],
    year_from: int | None = None,
    year_to: int | None = None,
    doc_types: list[str] | None = None,
    exclude_terms: list[str] | None = None,
    required_topic_terms: list[str] | None = None,
) -> list[Paper]:
    """Apply consistent post-fetch filtering across heterogeneous academic sources."""
    allowed_types = {t.strip().lower() for t in (doc_types or []) if t.strip()}
    excludes = [normalize_scientific_text(t).lower().strip() for t in (exclude_terms or []) if t.strip()]
    required = [normalize_scientific_text(t).lower().strip() for t in (required_topic_terms or []) if t.strip()]

    kept: list[Paper] = []
    for p in papers:
        if year_from is not None and p.year is not None and p.year < year_from:
            continue
        if year_to is not None and p.year is not None and p.year > year_to:
            continue
        if allowed_types and p.doc_type and p.doc_type.lower() not in allowed_types:
            continue
        haystack = normalize_scientific_text(f"{p.title}\n{p.abstract}").lower()
        if excludes and any(ex in haystack for ex in excludes):
            continue
        if required and not any(req in haystack for req in required):
            continue
        kept.append(p)
    return kept


def fetch_from_sources_detailed(
    query: str,
    sources: list[str] | None = None,
    limit_per_source: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    doc_types: list[str] | None = None,
    exclude_terms: list[str] | None = None,
    required_topic_terms: list[str] | None = None,
) -> tuple[list[Paper], SearchRunRecord]:
    """Query multiple academic APIs concurrently and return `(deduped_papers, SearchRunRecord)`."""
    chosen = [s.strip().lower() for s in (sources or DEFAULT_SOURCES) if s.strip()]
    collected: list[Paper] = []
    warnings: list[str] = []
    sources_succeeded: list[str] = []
    sources_failed: dict[str, str] = {}
    per_source_counts: dict[str, int] = {}

    valid_tasks: list[tuple[str, Callable[..., list[Paper]]]] = []
    for name in chosen:
        fn = SOURCE_REGISTRY.get(name)
        if fn is None:
            msg = f"Unknown source '{name}' (valid: {', '.join(SOURCE_REGISTRY)})"
            warnings.append(msg)
            sources_failed[name] = msg
        else:
            valid_tasks.append((name, fn))

    def _call_source(item: tuple[str, Callable[..., list[Paper]]]) -> tuple[str, list[Paper], str | None]:
        src_name, src_fn = item
        try:
            kwargs: dict[str, object] = {
                "query": query,
                "limit": limit_per_source,
                "year_from": year_from,
                "year_to": year_to,
            }
            sig = inspect.signature(src_fn)
            if "doc_types" in sig.parameters and doc_types:
                kwargs["doc_types"] = doc_types
            res = src_fn(**kwargs)
            return src_name, res, None
        except SourceFetchError as exc:
            return src_name, [], str(exc)
        except Exception as exc:
            return src_name, [], f"unexpected error ({exc})"

    results_list: list[tuple[str, list[Paper], str | None]] = []
    if len(valid_tasks) == 1:
        results_list.append(_call_source(valid_tasks[0]))
    elif len(valid_tasks) > 1:
        with ThreadPoolExecutor(max_workers=len(valid_tasks)) as pool:
            results_list = list(pool.map(_call_source, valid_tasks))

    for src_name, papers, err in results_list:
        if err:
            sources_failed[src_name] = err
            warnings.append(f"{src_name}: {err}")
            per_source_counts[src_name] = 0
        else:
            sources_succeeded.append(src_name)
            per_source_counts[src_name] = len(papers)
            collected.extend(papers)

    raw_count = len(collected)
    filtered = _filter_papers(
        collected,
        year_from=year_from,
        year_to=year_to,
        doc_types=doc_types,
        exclude_terms=exclude_terms,
        required_topic_terms=required_topic_terms,
    )
    deduped = deduplicate_papers(filtered)

    record = SearchRunRecord(
        searched_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        query=query,
        sources_requested=chosen,
        sources_succeeded=sources_succeeded,
        sources_failed=sources_failed,
        filters={
            "limit_per_source": limit_per_source,
            "year_from": year_from,
            "year_to": year_to,
            "doc_types": list(doc_types or []),
            "exclude_terms": list(exclude_terms or []),
            "required_topic_terms": list(required_topic_terms or []),
        },
        per_source_counts=per_source_counts,
        raw_count=raw_count,
        deduplicated_count=len(deduped),
        warnings=warnings,
    )
    return deduped, record


def fetch_from_sources(
    query: str,
    sources: list[str] | None = None,
    limit_per_source: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    doc_types: list[str] | None = None,
    exclude_terms: list[str] | None = None,
    required_topic_terms: list[str] | None = None,
) -> tuple[list[Paper], list[str]]:
    """Backward-compatible wrapper returning `(deduplicated_papers, warnings)`."""
    papers, record = fetch_from_sources_detailed(
        query=query,
        sources=sources,
        limit_per_source=limit_per_source,
        year_from=year_from,
        year_to=year_to,
        doc_types=doc_types,
        exclude_terms=exclude_terms,
        required_topic_terms=required_topic_terms,
    )
    return papers, record.warnings


def fetch_by_doi(doi: str) -> Paper | None:
    """Resolve a DOI via OpenAlex first (richer concepts/OA PDF), falling back to Crossref."""
    cleaned = normalize_doi(doi)
    if not cleaned:
        return None
    for fetcher in (fetch_openalex_doi, fetch_crossref_doi):
        try:
            paper = fetcher(cleaned)
            if paper:
                return paper
        except SourceFetchError:
            continue
    return None


__all__ = [
    "DEFAULT_SOURCES",
    "SOURCE_REGISTRY",
    "SourceFetchError",
    "deduplicate_papers",
    "download_pdf",
    "fetch_arxiv_id",
    "fetch_by_doi",
    "fetch_from_sources",
    "fetch_from_sources_detailed",
    "normalize_arxiv_id",
    "normalize_doi",
]
