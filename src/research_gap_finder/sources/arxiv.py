"""arXiv zero-API-key Atom feed client with direct PDF URL discovery."""

from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET

from ..models import Paper
from ..parsers.sections import clean_extracted_text
from .base import http_get_bytes, normalize_arxiv_id

_ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def _parse_atom_entries(xml_bytes: bytes) -> list[Paper]:
    root = ET.fromstring(xml_bytes)
    papers: list[Paper] = []

    for entry in root.findall("atom:entry", _ATOM_NS):
        title_el = entry.find("atom:title", _ATOM_NS)
        title = re.sub(r"\s+", " ", (title_el.text or "")).strip() if title_el is not None else ""
        if not title or title.lower() == "error":
            continue

        id_el = entry.find("atom:id", _ATOM_NS)
        raw_url = (id_el.text or "").strip() if id_el is not None else ""
        arxiv_id = normalize_arxiv_id(raw_url)
        if not arxiv_id:
            continue

        summary_el = entry.find("atom:summary", _ATOM_NS)
        abstract = clean_extracted_text(summary_el.text or "") if summary_el is not None else ""

        authors: list[str] = []
        for author_el in entry.findall("atom:author", _ATOM_NS):
            name_el = author_el.find("atom:name", _ATOM_NS)
            if name_el is not None and (name_el.text or "").strip():
                authors.append(name_el.text.strip())

        published_el = entry.find("atom:published", _ATOM_NS)
        year: int | None = None
        if published_el is not None and published_el.text and len(published_el.text) >= 4:
            if published_el.text[:4].isdigit():
                year = int(published_el.text[:4])

        doi_el = entry.find("arxiv:doi", _ATOM_NS)
        doi = (doi_el.text or "").strip().lower() if doi_el is not None and doi_el.text else None

        categories: list[str] = []
        for cat_el in entry.findall("atom:category", _ATOM_NS):
            term = cat_el.attrib.get("term", "").strip()
            if term and term not in categories:
                categories.append(term)

        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        for link_el in entry.findall("atom:link", _ATOM_NS):
            if link_el.attrib.get("title") == "pdf" and link_el.attrib.get("href"):
                pdf_url = link_el.attrib["href"]
                break

        papers.append(
            Paper(
                paper_id=f"arxiv-{arxiv_id.replace('/', '_')}",
                title=title,
                authors=authors,
                year=year,
                venue="arXiv",
                doi=doi,
                arxiv_id=arxiv_id,
                url=raw_url or f"https://arxiv.org/abs/{arxiv_id}",
                pdf_url=pdf_url,
                source="arxiv",
                abstract=abstract,
                sections={"abstract": abstract} if abstract else {},
                concepts=categories[:8],
                has_full_text=False,
            )
        )
    return papers


def search_arxiv(
    query: str,
    limit: int = 20,
    year_from: int | None = None,
    year_to: int | None = None,
) -> list[Paper]:
    """Search arXiv preprints for a query (no API key required)."""
    # Fetch slightly more if year filtering is requested
    fetch_count = min(max(limit * 2 if (year_from or year_to) else limit, 10), 100)
    params = urllib.parse.urlencode(
        {
            "search_query": f"all:{query}",
            "start": "0",
            "max_results": str(fetch_count),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    xml_bytes = http_get_bytes(url, timeout=25.0)
    papers = _parse_atom_entries(xml_bytes)

    filtered: list[Paper] = []
    for p in papers:
        if year_from is not None and p.year is not None and p.year < year_from:
            continue
        if year_to is not None and p.year is not None and p.year > year_to:
            continue
        filtered.append(p)
        if len(filtered) >= limit:
            break
    return filtered


def fetch_arxiv_id(arxiv_id: str) -> Paper | None:
    """Fetch a single arXiv preprint by ID or URL."""
    cleaned = normalize_arxiv_id(arxiv_id)
    if not cleaned:
        return None
    url = f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(cleaned)}"
    xml_bytes = http_get_bytes(url, timeout=25.0)
    papers = _parse_atom_entries(xml_bytes)
    return papers[0] if papers else None
