"""Crossref zero-API-key REST client with pagination and document-type filtering."""

from __future__ import annotations

import hashlib
import html
import re
import urllib.parse
from typing import Any

from ..models import Paper
from ..parsers.sections import clean_extracted_text
from .base import http_get_json, normalize_doi

_XML_TAG_RE = re.compile(r"<[^>]+>")

_CANONICAL_TO_CROSSREF_TYPES: dict[str, list[str]] = {
    "article": ["journal-article"],
    "preprint": ["posted-content"],
    "proceedings": ["proceedings-article"],
    "book-chapter": ["book-chapter"],
    "review": ["journal-article"],
}


def _clean_jats_abstract(raw_abstract: str | None) -> str:
    if not raw_abstract:
        return ""
    stripped = _XML_TAG_RE.sub(" ", raw_abstract)
    unescaped = html.unescape(stripped)
    unescaped = re.sub(r"^\s*abstract\s*:?\s*", "", unescaped, flags=re.IGNORECASE)
    unescaped = re.sub(r"\s+", " ", unescaped)
    unescaped = re.sub(r"\s+([.,;:!?])", r"\1", unescaped)
    return clean_extracted_text(unescaped)


def _normalize_crossref_doc_type(raw_type: str | None) -> str:
    t = (raw_type or "").strip().lower()
    if t == "journal-article":
        return "article"
    if t == "posted-content":
        return "preprint"
    if t == "proceedings-article":
        return "proceedings"
    if t == "book-chapter":
        return "book-chapter"
    return t or "other"


def _item_to_paper(item: dict[str, Any]) -> Paper | None:
    titles = item.get("title") or []
    title = (titles[0] if titles else "").strip()
    if not title:
        return None

    authors: list[str] = []
    for author in item.get("author") or []:
        given = (author.get("given") or "").strip()
        family = (author.get("family") or "").strip()
        full = f"{given} {family}".strip() or (author.get("name") or "").strip()
        if full:
            authors.append(full)

    year: int | None = None
    for date_key in ("published-print", "published-online", "issued", "created"):
        parts = (item.get(date_key) or {}).get("date-parts") or []
        if parts and parts[0] and isinstance(parts[0][0], int):
            year = parts[0][0]
            break

    containers = item.get("container-title") or []
    venue = (containers[0] if containers else "").strip()
    doi = normalize_doi(item.get("DOI"))
    abstract = _clean_jats_abstract(item.get("abstract"))
    url = item.get("URL") or (f"https://doi.org/{doi}" if doi else None)

    pdf_url: str | None = None
    for link in item.get("link") or []:
        if "pdf" in (link.get("content-type") or "").lower() and link.get("URL"):
            pdf_url = link["URL"]
            break

    subjects = [s.strip() for s in (item.get("subject") or []) if isinstance(s, str) and s.strip()]
    digest = hashlib.sha1((doi or title).encode("utf-8")).hexdigest()[:12]

    return Paper(
        paper_id=f"crossref-{digest}",
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
        url=url,
        pdf_url=pdf_url,
        source="crossref",
        doc_type=_normalize_crossref_doc_type(item.get("type")),
        abstract=abstract,
        sections={"abstract": abstract} if abstract else {},
        concepts=subjects[:8],
        citations=item.get("is-referenced-by-count"),
        has_full_text=False,
    )


def search_crossref(
    query: str,
    limit: int = 20,
    year_from: int | None = None,
    year_to: int | None = None,
    doc_types: list[str] | None = None,
    require_abstract: bool = False,
    max_pages: int = 5,
) -> list[Paper]:
    """Search Crossref works with offset pagination and optional document-type filters.

    Note: `require_abstract` defaults to False because major publishers (Elsevier,
    Wiley, ACS, RSC) often omit Crossref abstracts while indexing exact titles and DOIs
    crucial for overlap/anti-scooping audits.
    """
    if limit <= 0:
        return []

    filters: list[str] = []
    if require_abstract:
        filters.append("has-abstract:true")
    if year_from is not None:
        filters.append(f"from-pub-date:{year_from}")
    if year_to is not None:
        filters.append(f"until-pub-date:{year_to}")
    if doc_types:
        cr_types: list[str] = []
        for dt in doc_types:
            for mapped in _CANONICAL_TO_CROSSREF_TYPES.get(dt.strip().lower(), [dt.strip().lower()]):
                if mapped and mapped not in cr_types:
                    cr_types.append(mapped)
        for cr_t in cr_types:
            filters.append(f"type:{cr_t}")

    papers: list[Paper] = []
    page_size = max(1, min(limit, 100))
    offset = 0

    for _ in range(max_pages):
        remaining = limit - len(papers)
        if remaining <= 0:
            break
        rows = max(1, min(page_size, remaining))
        params: dict[str, str] = {
            "query": query,
            "rows": str(rows),
            "offset": str(offset),
        }
        if filters:
            params["filter"] = ",".join(filters)

        url = f"https://api.crossref.org/works?{urllib.parse.urlencode(params)}"
        payload = http_get_json(url, timeout=25.0)
        items = (payload.get("message") or {}).get("items") or []
        if not items:
            break
        for item in items:
            paper = _item_to_paper(item)
            if paper:
                papers.append(paper)
                if len(papers) >= limit:
                    break
        if len(items) < rows:
            break
        offset += len(items)

    return papers[:limit]


def fetch_crossref_doi(doi: str) -> Paper | None:
    """Fetch a single work from Crossref by DOI."""
    cleaned = normalize_doi(doi)
    if not cleaned:
        return None
    url = f"https://api.crossref.org/works/{urllib.parse.quote(cleaned, safe='')}"
    payload = http_get_json(url, timeout=20.0)
    message = payload.get("message")
    if isinstance(message, dict):
        return _item_to_paper(message)
    return None
