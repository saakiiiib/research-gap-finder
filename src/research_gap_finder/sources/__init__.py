"""Unified multi-source paper fetcher (OpenAlex, arXiv, Crossref, Europe PMC, Semantic Scholar)."""

from __future__ import annotations

from collections.abc import Callable

from ..models import Paper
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


def fetch_from_sources(
    query: str,
    sources: list[str] | None = None,
    limit_per_source: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
) -> tuple[list[Paper], list[str]]:
    """Query multiple academic APIs, deduplicate results, and return `(papers, warnings)`."""
    chosen = [s.strip().lower() for s in (sources or DEFAULT_SOURCES) if s.strip()]
    collected: list[Paper] = []
    warnings: list[str] = []

    for name in chosen:
        fn = SOURCE_REGISTRY.get(name)
        if fn is None:
            warnings.append(f"Unknown source '{name}' (valid: {', '.join(SOURCE_REGISTRY)})")
            continue
        try:
            papers = fn(
                query=query,
                limit=limit_per_source,
                year_from=year_from,
                year_to=year_to,
            )
            collected.extend(papers)
        except SourceFetchError as exc:
            warnings.append(f"{name}: {exc}")
        except Exception as exc:
            warnings.append(f"{name}: unexpected error ({exc})")

    return deduplicate_papers(collected), warnings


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
    "normalize_arxiv_id",
    "normalize_doi",
]
