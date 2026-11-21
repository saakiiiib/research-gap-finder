"""Unpaywall v2 legal Open Access resolver (Green, Gold, Hybrid, Bronze OA)."""

from __future__ import annotations

import os
import urllib.parse
from typing import Any

from ..http_client import DEFAULT_EMAIL, http_get_json
from ..models import AccessCandidate, PaperQuery


def parse_unpaywall_payload(query: PaperQuery, payload: dict[str, Any]) -> list[AccessCandidate]:
    """Extract all legal OA locations from an Unpaywall v2 JSON response."""
    if not query.title and payload.get("title"):
        query.title = str(payload["title"]).strip()
    if query.year is None and isinstance(payload.get("year"), int):
        query.year = payload["year"]
    if not query.venue and payload.get("journal_name"):
        query.venue = str(payload["journal_name"]).strip()
    if not query.publisher and payload.get("publisher"):
        query.publisher = str(payload["publisher"]).strip()
    if not query.authors and isinstance(payload.get("z_authors"), list):
        names: list[str] = []
        for a in payload["z_authors"]:
            if not isinstance(a, dict):
                continue
            given = (a.get("given") or "").strip()
            family = (a.get("family") or "").strip()
            full = f"{given} {family}".strip()
            if full:
                names.append(full)
        if names:
            query.authors = names

    oa_status = str(payload.get("oa_status") or "closed").lower()
    raw_locations: list[dict[str, Any]] = []
    if isinstance(payload.get("best_oa_location"), dict):
        raw_locations.append(payload["best_oa_location"])
    for loc in payload.get("oa_locations") or []:
        if isinstance(loc, dict):
            raw_locations.append(loc)

    candidates: list[AccessCandidate] = []
    seen: set[str] = set()
    for loc in raw_locations:
        version = str(loc.get("version") or "unknown")
        host_type = str(loc.get("host_type") or "unknown")
        license_str = loc.get("license")
        repo_name = loc.get("repository_institution") or loc.get("host_type") or "Unpaywall OA"
        is_best = bool(loc.get("is_best"))
        note = "Unpaywall best_oa_location" if is_best else "Unpaywall oa_location"

        pdf_url = (loc.get("url_for_pdf") or "").strip()
        landing_url = (loc.get("url_for_landing_page") or loc.get("url") or "").strip()

        if pdf_url and pdf_url not in seen:
            seen.add(pdf_url)
            candidates.append(
                AccessCandidate(
                    provider="unpaywall",
                    url=pdf_url,
                    url_type="pdf",
                    oa_status=oa_status if oa_status != "closed" else "green",
                    version=version,
                    host_type=host_type,
                    license=license_str,
                    repository_name=str(repo_name),
                    is_direct_pdf=True,
                    notes=note,
                )
            )
        if landing_url and landing_url not in seen:
            seen.add(landing_url)
            candidates.append(
                AccessCandidate(
                    provider="unpaywall",
                    url=landing_url,
                    url_type="landing_page",
                    oa_status=oa_status if oa_status != "closed" else "green",
                    version=version,
                    host_type=host_type,
                    license=license_str,
                    repository_name=str(repo_name),
                    is_direct_pdf=False,
                    notes=note,
                )
            )
    return candidates


def resolve_unpaywall(
    query: PaperQuery,
    *,
    email: str | None = None,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Query Unpaywall v2 for a DOI."""
    if not query.doi:
        return [], "Skipped (requires DOI)"
    contact_email = email or os.environ.get("UNPAYWALL_EMAIL") or DEFAULT_EMAIL
    encoded_doi = urllib.parse.quote(query.doi, safe="")
    params = urllib.parse.urlencode({"email": contact_email})
    url = f"https://api.unpaywall.org/v2/{encoded_doi}?{params}"
    payload = http_get_json(url, timeout=timeout)
    cands = parse_unpaywall_payload(query, payload)
    status = payload.get("oa_status") or "closed"
    if cands:
        return cands, f"Unpaywall oa_status={status} ({len(cands)} link(s))"
    return [], f"Unpaywall reports oa_status={status} (no OA copy indexed)"
