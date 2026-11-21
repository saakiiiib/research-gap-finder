"""Open Access Button / OA.Works availability provider (with graceful sunset handling).

Note: OA.Works retired InstantILL in November 2025 and legacy Open Access Button API
endpoints may return HTTP 410 Gone or HTTP 502 Bad Gateway. This provider supports an
optional custom endpoint / `OA_BUTTON_API_KEY` and degrades cleanly when unreachable.
"""

from __future__ import annotations

import os
import urllib.parse
from typing import Any

from ..http_client import HttpRequestError, http_get_json
from ..models import AccessCandidate, PaperQuery


def parse_oabutton_payload(payload: dict[str, Any]) -> list[AccessCandidate]:
    """Parse an Open Access Button `/find` or `/availability` JSON response."""
    candidates: list[AccessCandidate] = []
    seen: set[str] = set()

    # Format 1: /find response (`url`, `meta`, `data`)
    direct_url = (payload.get("url") or "").strip()
    if direct_url:
        seen.add(direct_url)
        is_pdf = direct_url.lower().endswith(".pdf") or "/pdf/" in direct_url.lower()
        candidates.append(
            AccessCandidate(
                provider="open_access_button",
                url=direct_url,
                url_type="pdf" if is_pdf else "landing_page",
                oa_status="green",
                version=str(payload.get("version") or "unknown"),
                host_type="repository",
                repository_name="Open Access Button",
                is_direct_pdf=is_pdf,
                notes="Open Access Button `/find` OA URL",
            )
        )

    # Format 2: /availability response (`data.availability[].url`)
    data_obj = payload.get("data") or {}
    if isinstance(data_obj, dict):
        for entry in data_obj.get("availability") or []:
            if not isinstance(entry, dict):
                continue
            url = (entry.get("url") or "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            is_pdf = url.lower().endswith(".pdf") or "/pdf/" in url.lower()
            candidates.append(
                AccessCandidate(
                    provider="open_access_button",
                    url=url,
                    url_type="pdf" if is_pdf else "landing_page",
                    oa_status="green",
                    version="unknown",
                    host_type="repository",
                    repository_name="Open Access Button",
                    is_direct_pdf=is_pdf,
                    notes=f"Open Access Button availability ({entry.get('type') or 'article'})",
                )
            )

    return candidates


def resolve_open_access_button(
    query: PaperQuery,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: float = 12.0,
) -> tuple[list[AccessCandidate], str]:
    """Query Open Access Button availability endpoint if reachable."""
    if not query.doi and not query.title:
        return [], "Skipped (no DOI or title)"

    endpoint_base = (
        base_url
        or os.environ.get("OA_BUTTON_BASE_URL")
        or "https://api.openaccessbutton.org/find"
    )
    key = api_key or os.environ.get("OA_BUTTON_API_KEY")
    params: dict[str, str] = {}
    if query.doi:
        params["id"] = query.doi
    elif query.title:
        params["title"] = query.title

    headers = {"x-apikey": key} if key else None
    url = f"{endpoint_base}?{urllib.parse.urlencode(params)}"
    try:
        payload = http_get_json(url, timeout=timeout, retries=0, headers=headers)
    except HttpRequestError as exc:
        if exc.status_code in {410, 502, 503, 504}:
            raise HttpRequestError(
                f"Legacy OA.Works / Open Access Button endpoint unavailable (HTTP {exc.status_code}); "
                "OA.Works retired InstantILL in Nov 2025 — use Unpaywall/OpenAlex/CORE or local author-request draft.",
                status_code=exc.status_code,
                url=url,
            ) from exc
        raise

    cands = parse_oabutton_payload(payload)
    if cands:
        return cands, f"Open Access Button returned {len(cands)} OA link(s)"
    return [], "Open Access Button found no OA copy"
