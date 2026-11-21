"""CORE API v3 legal open-access institutional repository aggregator."""

from __future__ import annotations

import os
import urllib.parse
from typing import Any

from ..http_client import (
    authors_overlap,
    http_get_json,
    is_likely_pdf_url,
    is_valid_http_url,
    normalize_doi,
    title_similarity,
)
from ..models import AccessCandidate, PaperQuery


def _extract_core_authors(item: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for author in item.get("authors") or []:
        if isinstance(author, dict) and author.get("name"):
            names.append(str(author["name"]).strip())
        elif isinstance(author, str) and author.strip():
            names.append(author.strip())
    return names


def parse_core_results(query: PaperQuery, payload: dict[str, Any]) -> list[AccessCandidate]:
    """Extract legal OA repository PDF and source links from a CORE v3 response."""
    results = payload.get("results") or []
    candidates: list[AccessCandidate] = []
    seen: set[str] = set()

    for item in results:
        if not isinstance(item, dict):
            continue
        item_doi = normalize_doi(item.get("doi"))
        item_title = (item.get("title") or "").strip()
        item_authors = _extract_core_authors(item)

        if query.doi:
            if item_doi:
                if query.doi != item_doi:
                    continue
            else:
                # CORE search can return papers that merely cite the DOI; require title + author match
                if not query.title or title_similarity(query.title, item_title) < 0.85:
                    continue
                if query.authors and item_authors and not authors_overlap(query.authors, item_authors):
                    continue
        elif query.title:
            if title_similarity(query.title, item_title) < 0.85:
                continue
            if query.authors and item_authors and not authors_overlap(query.authors, item_authors):
                continue

        if not query.title and item_title:
            query.title = item_title

        data_providers = item.get("dataProviders") or []
        repo_name = (
            data_providers[0].get("name")
            if data_providers and isinstance(data_providers[0], dict) and data_providers[0].get("name")
            else "CORE Repository"
        )

        download_url = (item.get("downloadUrl") or "").strip()
        if is_valid_http_url(download_url) and download_url not in seen:
            seen.add(download_url)
            candidates.append(
                AccessCandidate(
                    provider="core",
                    url=download_url,
                    url_type="pdf",
                    oa_status="green",
                    version="unknown",
                    host_type="repository",
                    repository_name=str(repo_name),
                    is_direct_pdf=True,
                    notes="CORE repository full-text downloadUrl",
                )
            )

        for src_url in item.get("sourceFulltextUrls") or []:
            if not isinstance(src_url, str):
                continue
            cleaned = src_url.strip()
            if not is_valid_http_url(cleaned) or cleaned in seen:
                continue
            seen.add(cleaned)
            is_pdf = is_likely_pdf_url(cleaned)
            candidates.append(
                AccessCandidate(
                    provider="core",
                    url=cleaned,
                    url_type="pdf" if is_pdf else "landing_page",
                    oa_status="green",
                    version="unknown",
                    host_type="repository",
                    repository_name=str(repo_name),
                    is_direct_pdf=is_pdf,
                    notes="CORE sourceFulltextUrls",
                )
            )

        links = item.get("links") or []
        for link_obj in links:
            if not isinstance(link_obj, dict):
                continue
            ltype = str(link_obj.get("type") or "").lower()
            lurl = (link_obj.get("url") or "").strip()
            if is_valid_http_url(lurl) and lurl not in seen and ltype in {"download", "reader"}:
                seen.add(lurl)
                candidates.append(
                    AccessCandidate(
                        provider="core",
                        url=lurl,
                        url_type="pdf" if ltype == "download" else "landing_page",
                        oa_status="green",
                        version="unknown",
                        host_type="repository",
                        repository_name=str(repo_name),
                        is_direct_pdf=(ltype == "download"),
                        notes=f"CORE {ltype} link",
                    )
                )

    return candidates


def resolve_core(
    query: PaperQuery,
    *,
    api_key: str | None = None,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Query CORE v3 by DOI or title (free CORE_API_KEY strongly recommended)."""
    key = api_key or os.environ.get("CORE_API_KEY")
    headers = {"Authorization": f"Bearer {key}"} if key else None

    if query.doi:
        q = f'doi:"{query.doi}"'
    elif query.title:
        clean_title = query.title.replace('"', " ").strip()
        q = f'title:"{clean_title}"'
    else:
        return [], "Skipped (no DOI or title)"

    params = urllib.parse.urlencode({"q": q, "limit": "5"})
    url = f"https://api.core.ac.uk/v3/search/works/?{params}"
    payload = http_get_json(url, timeout=timeout, retries=0, headers=headers)
    cands = parse_core_results(query, payload)
    if cands:
        return cands, f"CORE v3 returned {len(cands)} repository link(s)"
    return [], "CORE v3 returned no repository full text"
