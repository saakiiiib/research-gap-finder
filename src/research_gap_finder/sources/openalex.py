"""OpenAlex zero-API-key academic paper client (multi-disciplinary)."""

from __future__ import annotations

import hashlib
import urllib.parse
from typing import Any

from ..models import Paper
from ..parsers.sections import clean_extracted_text
from .base import http_get_json, normalize_doi


def reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str:
    """Reconstruct plain-text abstract from OpenAlex's inverted index representation."""
    if not inverted_index or not isinstance(inverted_index, dict):
        return ""
    positions: list[tuple[int, str]] = []
    for word, idx_list in inverted_index.items():
        if not isinstance(idx_list, list):
            continue
        for pos in idx_list:
            positions.append((int(pos), word))
    if not positions:
        return ""
    positions.sort(key=lambda pair: pair[0])
    return clean_extracted_text(" ".join(word for _, word in positions))


def _work_to_paper(work: dict[str, Any]) -> Paper | None:
    title = (work.get("display_name") or work.get("title") or "").strip()
    if not title:
        return None

    authors: list[str] = []
    for authorship in work.get("authorships") or []:
        author_obj = authorship.get("author") or {}
        name = (author_obj.get("display_name") or "").strip()
        if name:
            authors.append(name)

    year = work.get("publication_year")
    if isinstance(year, str) and year.isdigit():
        year = int(year)
    elif not isinstance(year, int):
        year = None

    primary_loc = work.get("primary_location") or {}
    source_obj = primary_loc.get("source") or {}
    venue = (source_obj.get("display_name") or "").strip()

    doi = normalize_doi(work.get("doi"))
    oa_info = work.get("open_access") or {}
    pdf_url = primary_loc.get("pdf_url") or None
    if not pdf_url and oa_info.get("oa_url") and str(oa_info["oa_url"]).lower().endswith(".pdf"):
        pdf_url = oa_info["oa_url"]

    landing_url = primary_loc.get("landing_page_url") or work.get("id")
    if doi and not landing_url:
        landing_url = f"https://doi.org/{doi}"

    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    concepts: list[str] = []
    for topic in work.get("topics") or []:
        name = (topic.get("display_name") or "").strip()
        if name and name not in concepts:
            concepts.append(name)
    for concept in work.get("concepts") or []:
        score = concept.get("score") or 0
        name = (concept.get("display_name") or "").strip()
        if name and score >= 0.35 and name not in concepts:
            concepts.append(name)

    raw_id = str(work.get("id") or "")
    short_id = raw_id.rsplit("/", 1)[-1] if "/" in raw_id else hashlib.sha1(title.encode()).hexdigest()[:12]
    sections = {"abstract": abstract} if abstract else {}

    return Paper(
        paper_id=f"openalex-{short_id}",
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
        url=landing_url,
        pdf_url=pdf_url,
        source="openalex",
        abstract=abstract,
        sections=sections,
        concepts=concepts[:10],
        citations=work.get("cited_by_count"),
        has_full_text=False,
    )


def search_openalex(
    query: str,
    limit: int = 20,
    year_from: int | None = None,
    year_to: int | None = None,
) -> list[Paper]:
    """Search OpenAlex works for a topic query (no API key required)."""
    per_page = max(1, min(limit, 100))
    params: dict[str, str] = {
        "search": query,
        "per-page": str(per_page),
        "sort": "relevance_score:desc",
    }
    filters: list[str] = ["type:article|preprint|book-chapter|dissertation"]
    if year_from is not None:
        filters.append(f"from_publication_date:{year_from}-01-01")
    if year_to is not None:
        filters.append(f"to_publication_date:{year_to}-12-31")
    if filters:
        params["filter"] = ",".join(filters)

    url = f"https://api.openalex.org/works?{urllib.parse.urlencode(params)}"
    payload = http_get_json(url)
    papers: list[Paper] = []
    for work in payload.get("results") or []:
        paper = _work_to_paper(work)
        if paper:
            papers.append(paper)
    return papers[:limit]


def fetch_openalex_doi(doi: str) -> Paper | None:
    """Fetch a single work from OpenAlex by DOI."""
    cleaned = normalize_doi(doi)
    if not cleaned:
        return None
    encoded = urllib.parse.quote(f"https://doi.org/{cleaned}", safe="")
    url = f"https://api.openalex.org/works/{encoded}"
    work = http_get_json(url)
    return _work_to_paper(work)
