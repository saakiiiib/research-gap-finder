"""Crossref REST API metadata & official OA/TDM link provider."""

from __future__ import annotations

import urllib.parse
from typing import Any

from ..http_client import http_get_json, normalize_doi, title_similarity
from ..models import AccessCandidate, PaperQuery


def _enrich_query_from_message(query: PaperQuery, msg: dict[str, Any]) -> None:
    if not query.doi and msg.get("DOI"):
        query.doi = normalize_doi(msg.get("DOI"))
    titles = msg.get("title") or []
    if not query.title and titles and isinstance(titles[0], str):
        query.title = titles[0].strip()
    if not query.authors:
        authors: list[str] = []
        for author in msg.get("author") or []:
            given = (author.get("given") or "").strip()
            family = (author.get("family") or "").strip()
            full = f"{given} {family}".strip() or (author.get("name") or "").strip()
            if full:
                authors.append(full)
        if authors:
            query.authors = authors
    if query.year is None:
        for date_key in ("published-print", "published-online", "issued", "created"):
            parts = (msg.get(date_key) or {}).get("date-parts") or []
            if parts and parts[0] and isinstance(parts[0][0], int):
                query.year = parts[0][0]
                break
    containers = msg.get("container-title") or []
    if not query.venue and containers and isinstance(containers[0], str):
        query.venue = containers[0].strip()
    if not query.publisher and msg.get("publisher"):
        query.publisher = str(msg["publisher"]).strip()
    if not query.canonical_url:
        query.canonical_url = msg.get("URL") or (f"https://doi.org/{query.doi}" if query.doi else None)


def _has_open_license(msg: dict[str, Any]) -> tuple[bool, str | None]:
    for lic in msg.get("license") or []:
        url = str(lic.get("URL") or "").strip()
        low = url.lower()
        if "creativecommons.org/licenses/" in low or "creativecommons.org/publicdomain/" in low:
            return True, url
    return False, None


def parse_crossref_message(
    query: PaperQuery,
    msg: dict[str, Any],
) -> tuple[list[AccessCandidate], list[str]]:
    """Parse a Crossref work record into metadata enrichment, OA candidates, and TDM hints."""
    _enrich_query_from_message(query, msg)
    candidates: list[AccessCandidate] = []
    tdm_hints: list[str] = []
    is_cc, cc_url = _has_open_license(msg)

    for link in msg.get("link") or []:
        url = (link.get("URL") or "").strip()
        if not url:
            continue
        content_type = (link.get("content-type") or "").lower()
        intended = (link.get("intended-application") or "").lower()
        if is_cc and "pdf" in content_type:
            candidates.append(
                AccessCandidate(
                    provider="crossref",
                    url=url,
                    url_type="pdf",
                    oa_status="gold",
                    version="publishedVersion",
                    host_type="publisher",
                    license=cc_url,
                    repository_name=query.publisher or "Crossref Publisher Link",
                    is_direct_pdf=True,
                    notes="Creative Commons licensed publisher PDF listed in Crossref metadata",
                )
            )
        elif intended == "text-mining" or "tdm" in url.lower() or "api.elsevier.com" in url.lower() or "onlinelibrary.wiley.com/doi/pdfdirect" in url.lower():
            tdm_hints.append(
                f"Publisher TDM endpoint ({content_type or 'unspecified'}): {url}"
            )

    # Helpful publisher-specific official TDM program hints
    pub = (query.publisher or "").lower()
    if "elsevier" in pub:
        tdm_hints.append(
            "Elsevier ScienceDirect TDM API: register an Elsevier API key (and institutional token if affiliated) at https://dev.elsevier.com/"
        )
    elif "wiley" in pub:
        tdm_hints.append(
            "Wiley TDM API: register a free non-commercial `Wiley-TDM-Client-Token` (requires institutional entitlement for subscribed titles) at https://onlinelibrary.wiley.com/library-info/resources/text-and-datamining"
        )
    elif "springer" in pub or "nature" in pub:
        tdm_hints.append(
            "Springer Nature API: register a free Open Access / Metadata / institutional TDM key at https://dev.springernature.com/"
        )

    return candidates, list(dict.fromkeys(tdm_hints))


def resolve_crossref(
    query: PaperQuery,
    *,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], list[str], str]:
    """Query Crossref by DOI or title to enrich metadata and detect CC/TDM links."""
    if query.doi:
        encoded = urllib.parse.quote(query.doi, safe="")
        payload = http_get_json(f"https://api.crossref.org/works/{encoded}", timeout=timeout)
        msg = payload.get("message")
        if isinstance(msg, dict):
            cands, hints = parse_crossref_message(query, msg)
            return cands, hints, "Enriched metadata via Crossref DOI lookup"
        return [], [], "Crossref returned no work message"

    if query.title:
        params = urllib.parse.urlencode({"query.title": query.title, "rows": "3"})
        payload = http_get_json(f"https://api.crossref.org/works?{params}", timeout=timeout)
        items = (payload.get("message") or {}).get("items") or []
        for item in items:
            titles = item.get("title") or []
            cand_title = titles[0] if titles else ""
            if title_similarity(query.title, cand_title) >= 0.85:
                cands, hints = parse_crossref_message(query, item)
                return cands, hints, f"Matched Crossref title -> DOI {query.doi or 'unknown'}"
        return [], [], "No high-confidence Crossref title match"

    return [], [], "Skipped (no DOI or title)"
