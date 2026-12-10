"""OpenAlex zero-API-key academic paper client with pagination and type filtering."""

from __future__ import annotations

import hashlib
import urllib.parse
from typing import Any

from ..models import Paper
from ..parsers.sections import clean_extracted_text
from .base import http_get_json, normalize_doi

_CANONICAL_TO_OPENALEX_TYPES: dict[str, list[str]] = {
    "article": ["article"],
    "review": ["review"],
    "preprint": ["preprint"],
    "proceedings": ["article", "proceedings-article"],
    "book-chapter": ["book-chapter"],
    "dissertation": ["dissertation"],
}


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


def _normalize_openalex_doc_type(raw_type: str | None) -> str:
    t = (raw_type or "").strip().lower()
    if t in ("journal-article", "article"):
        return "article"
    if t in ("review", "review-article"):
        return "review"
    if t in ("preprint", "posted-content"):
        return "preprint"
    if "proceeding" in t:
        return "proceedings"
    if "book" in t:
        return "book-chapter"
    return t or "other"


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
    best_oa_loc = work.get("best_oa_location") or {}
    all_locs = [primary_loc, best_oa_loc] + list(work.get("locations") or [])

    venue = ""
    for loc in all_locs:
        source_obj = (loc or {}).get("source") or {}
        cand_venue = (source_obj.get("display_name") or "").strip()
        if cand_venue:
            venue = cand_venue
            break

    doi = normalize_doi(work.get("doi"))
    oa_info = work.get("open_access") or {}
    pdf_url: str | None = None
    for loc in all_locs:
        cand_pdf = (loc or {}).get("pdf_url")
        if cand_pdf and isinstance(cand_pdf, str) and cand_pdf.strip():
            pdf_url = cand_pdf.strip()
            break
    if not pdf_url and oa_info.get("oa_url"):
        oa_url_str = str(oa_info["oa_url"]).strip()
        if oa_url_str.lower().endswith(".pdf") or "arxiv.org/pdf/" in oa_url_str.lower():
            pdf_url = oa_url_str

    landing_url = primary_loc.get("landing_page_url") or best_oa_loc.get("landing_page_url") or work.get("id")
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
        doc_type=_normalize_openalex_doc_type(work.get("type")),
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
    doc_types: list[str] | None = None,
    max_pages: int = 5,
) -> list[Paper]:
    """Search OpenAlex works with automatic pagination and optional document-type filtering."""
    if limit <= 0:
        return []

    oa_types: list[str] = []
    if doc_types:
        for dt in doc_types:
            mapped = _CANONICAL_TO_OPENALEX_TYPES.get(dt.strip().lower(), [dt.strip().lower()])
            for item in mapped:
                if item and item not in oa_types:
                    oa_types.append(item)
    else:
        oa_types = ["article", "review", "preprint", "book-chapter", "dissertation"]

    filters: list[str] = []
    if oa_types:
        filters.append(f"type:{'|'.join(oa_types)}")
    if year_from is not None:
        filters.append(f"from_publication_date:{year_from}-01-01")
    if year_to is not None:
        filters.append(f"to_publication_date:{year_to}-12-31")

    papers: list[Paper] = []
    page_size = max(1, min(limit, 100))
    page = 1

    while len(papers) < limit and page <= max_pages:
        remaining = limit - len(papers)
        per_page = max(1, min(page_size, remaining))
        params: dict[str, str] = {
            "search": query,
            "per-page": str(per_page),
            "page": str(page),
            "sort": "relevance_score:desc",
        }
        if filters:
            params["filter"] = ",".join(filters)

        url = f"https://api.openalex.org/works?{urllib.parse.urlencode(params)}"
        payload = http_get_json(url)
        results = payload.get("results") or []
        if not results:
            break
        for work in results:
            paper = _work_to_paper(work)
            if paper:
                papers.append(paper)
                if len(papers) >= limit:
                    break
        if len(results) < per_page:
            break
        page += 1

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
