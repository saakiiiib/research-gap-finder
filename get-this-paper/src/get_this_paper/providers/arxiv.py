"""arXiv Atom API legal preprint resolver (by arXiv ID or exact/high-similarity title)."""

from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET

from ..http_client import (
    authors_overlap,
    http_get_bytes,
    normalize_arxiv_id,
    normalize_doi,
    title_similarity,
)
from ..models import AccessCandidate, PaperQuery

_ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def parse_arxiv_feed(
    xml_bytes: bytes,
    query: PaperQuery,
    *,
    require_title_match: bool = False,
) -> list[AccessCandidate]:
    """Parse arXiv Atom XML into legal preprint PDF and abstract-page candidates."""
    root = ET.fromstring(xml_bytes)
    candidates: list[AccessCandidate] = []
    seen: set[str] = set()

    for entry in root.findall("atom:entry", _ATOM_NS):
        title_el = entry.find("atom:title", _ATOM_NS)
        entry_title = re.sub(r"\s+", " ", (title_el.text or "")).strip() if title_el is not None else ""
        if not entry_title or entry_title.lower() == "error":
            continue

        id_el = entry.find("atom:id", _ATOM_NS)
        raw_id = (id_el.text or "").strip() if id_el is not None else ""
        aid = normalize_arxiv_id(raw_id)
        if not aid:
            continue

        doi_el = entry.find("arxiv:doi", _ATOM_NS)
        entry_doi = normalize_doi(doi_el.text) if (doi_el is not None and doi_el.text) else None

        entry_authors: list[str] = []
        for author_el in entry.findall("atom:author", _ATOM_NS):
            name_el = author_el.find("atom:name", _ATOM_NS)
            if name_el is not None and (name_el.text or "").strip():
                entry_authors.append(name_el.text.strip())

        if require_title_match:
            doi_matches = bool(query.doi and entry_doi and query.doi == entry_doi)
            sim = title_similarity(query.title or "", entry_title)
            if not doi_matches:
                if sim < 0.85:
                    continue
                # Guard against short/generic title collisions (e.g., "Deep learning")
                if query.authors and entry_authors and not authors_overlap(query.authors, entry_authors):
                    continue

        # Enrich metadata if missing
        if not query.arxiv_id:
            query.arxiv_id = aid
        if not query.title:
            query.title = entry_title
        if not query.doi and entry_doi:
            query.doi = entry_doi
        if not query.authors and entry_authors:
            query.authors = entry_authors
        if query.year is None:
            pub_el = entry.find("atom:published", _ATOM_NS)
            if pub_el is not None and pub_el.text and pub_el.text[:4].isdigit():
                query.year = int(pub_el.text[:4])

        pdf_url = f"https://arxiv.org/pdf/{aid}.pdf"
        for link_el in entry.findall("atom:link", _ATOM_NS):
            if link_el.attrib.get("title") == "pdf" and link_el.attrib.get("href"):
                href = link_el.attrib["href"].strip()
                if href.startswith("http://arxiv.org/"):
                    href = "https://" + href[len("http://"):]
                pdf_url = href if href.endswith(".pdf") else f"{href}.pdf"
                break

        abs_url = f"https://arxiv.org/abs/{aid}"
        if pdf_url not in seen:
            seen.add(pdf_url)
            candidates.append(
                AccessCandidate(
                    provider="arxiv",
                    url=pdf_url,
                    url_type="pdf",
                    oa_status="preprint",
                    version="submittedVersion",
                    host_type="preprint",
                    repository_name="arXiv",
                    is_direct_pdf=True,
                    notes=f"arXiv preprint PDF ({aid})",
                )
            )
        if abs_url not in seen:
            seen.add(abs_url)
            candidates.append(
                AccessCandidate(
                    provider="arxiv",
                    url=abs_url,
                    url_type="landing_page",
                    oa_status="preprint",
                    version="submittedVersion",
                    host_type="preprint",
                    repository_name="arXiv",
                    is_direct_pdf=False,
                    notes=f"arXiv abstract & LaTeX source page ({aid})",
                )
            )
        # Stop after the strongest confirmed match
        break

    return candidates


def resolve_arxiv(
    query: PaperQuery,
    *,
    timeout: float = 20.0,
) -> tuple[list[AccessCandidate], str]:
    """Query arXiv by known arXiv ID or exact/high-similarity title match."""
    if query.arxiv_id:
        url = f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(query.arxiv_id)}"
        xml_bytes, _, _ = http_get_bytes(url, timeout=timeout)
        cands = parse_arxiv_feed(xml_bytes, query, require_title_match=False)
        if cands:
            return cands, f"Matched arXiv ID {query.arxiv_id}"
        return [], f"arXiv ID {query.arxiv_id} not found"

    if query.title:
        clean_title = re.sub(r'["():\[\]]+', " ", query.title).strip()
        clean_title = re.sub(r"\s+", " ", clean_title)
        params = urllib.parse.urlencode(
            {"search_query": f'ti:"{clean_title}"', "max_results": "5"}
        )
        url = f"https://export.arxiv.org/api/query?{params}"
        xml_bytes, _, _ = http_get_bytes(url, timeout=timeout)
        cands = parse_arxiv_feed(xml_bytes, query, require_title_match=True)
        if cands:
            return cands, f"Matched legal arXiv preprint by title ({query.arxiv_id})"
        return [], "No high-confidence arXiv preprint title match"

    return [], "Skipped (no arXiv ID or title)"
