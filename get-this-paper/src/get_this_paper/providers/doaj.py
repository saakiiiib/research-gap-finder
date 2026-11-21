"""DOAJ Search API provider for peer-reviewed Gold & Diamond Open Access articles."""

from __future__ import annotations

import urllib.parse
from typing import Any

from ..http_client import http_get_json
from ..models import AccessCandidate, PaperQuery


def parse_doaj_payload(query: PaperQuery, payload: dict[str, Any]) -> list[AccessCandidate]:
    """Extract Gold/Diamond OA full-text links from a DOAJ search response."""
    candidates: list[AccessCandidate] = []
    seen: set[str] = set()

    for res in payload.get("results") or []:
        bib = res.get("bibjson") or {}
        if not query.title and bib.get("title"):
            query.title = str(bib["title"]).strip()
        journal = bib.get("journal") or {}
        if not query.venue and journal.get("title"):
            query.venue = str(journal["title"]).strip()
        lic_list = journal.get("license") or []
        lic_type = lic_list[0].get("type") if lic_list and isinstance(lic_list[0], dict) else None

        for link in bib.get("link") or []:
            if not isinstance(link, dict):
                continue
            if str(link.get("type") or "").lower() != "fulltext":
                continue
            url = (link.get("url") or "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            ctype = str(link.get("content_type") or "").lower()
            is_pdf = "pdf" in ctype or url.lower().endswith(".pdf")
            candidates.append(
                AccessCandidate(
                    provider="doaj",
                    url=url,
                    url_type="pdf" if is_pdf else "landing_page",
                    oa_status="gold",
                    version="publishedVersion",
                    host_type="publisher",
                    license=lic_type,
                    repository_name=str(journal.get("title") or "DOAJ Gold OA Journal"),
                    is_direct_pdf=is_pdf,
                    notes="Directory of Open Access Journals (DOAJ) verified Gold OA",
                )
            )
    return candidates


def resolve_doaj(
    query: PaperQuery,
    *,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Query DOAJ for a DOI."""
    if not query.doi:
        return [], "Skipped (requires DOI)"
    encoded_q = urllib.parse.quote(f"doi:{query.doi}", safe=":")
    url = f"https://doaj.org/api/search/articles/{encoded_q}"
    payload = http_get_json(url, timeout=timeout)
    cands = parse_doaj_payload(query, payload)
    if cands:
        return cands, f"DOAJ verified Gold OA article ({len(cands)} link(s))"
    return [], "Not indexed in DOAJ"
