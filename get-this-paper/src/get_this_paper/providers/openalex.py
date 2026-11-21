"""OpenAlex Works API legal Open Access resolver and metadata enricher."""

from __future__ import annotations

import os
import urllib.parse
from typing import Any

from ..http_client import (
    DEFAULT_EMAIL,
    http_get_json,
    normalize_arxiv_id,
    normalize_doi,
    normalize_pmcid,
    title_similarity,
)
from ..models import AccessCandidate, PaperQuery


def parse_openalex_work(query: PaperQuery, work: dict[str, Any]) -> list[AccessCandidate]:
    """Extract metadata enrichment and all legal OA locations from an OpenAlex work."""
    if not query.doi and work.get("doi"):
        query.doi = normalize_doi(work.get("doi"))
    if not query.title and (work.get("display_name") or work.get("title")):
        query.title = str(work.get("display_name") or work.get("title")).strip()
    if query.year is None and isinstance(work.get("publication_year"), int):
        query.year = work["publication_year"]
    if not query.authors:
        names: list[str] = []
        for auth in work.get("authorships") or []:
            name = ((auth.get("author") or {}).get("display_name") or "").strip()
            if name:
                names.append(name)
        if names:
            query.authors = names

    ids = work.get("ids") or {}
    if not query.pmcid and ids.get("pmcid"):
        query.pmcid = normalize_pmcid(str(ids["pmcid"]))
    if not query.pmid and ids.get("pmid"):
        query.pmid = str(ids["pmid"]).rsplit("/", 1)[-1]

    primary_loc = work.get("primary_location") or {}
    primary_source = primary_loc.get("source") or {}
    if not query.venue and primary_source.get("display_name"):
        query.venue = str(primary_source["display_name"]).strip()
    if not query.publisher and primary_source.get("host_organization_name"):
        query.publisher = str(primary_source["host_organization_name"]).strip()

    oa_info = work.get("open_access") or {}
    oa_status = str(oa_info.get("oa_status") or "closed").lower()

    raw_locations: list[dict[str, Any]] = []
    if isinstance(work.get("best_oa_location"), dict):
        raw_locations.append(work["best_oa_location"])
    for loc in work.get("locations") or []:
        if isinstance(loc, dict):
            raw_locations.append(loc)

    candidates: list[AccessCandidate] = []
    seen: set[str] = set()

    for loc in raw_locations:
        landing = (loc.get("landing_page_url") or "").strip()
        pdf_url = (loc.get("pdf_url") or "").strip()
        # Cross-enrich arXiv ID if OpenAlex indexes an arXiv repository copy
        for probe in (landing, pdf_url):
            if "arxiv.org" in probe.lower() and not query.arxiv_id:
                aid = normalize_arxiv_id(probe)
                if aid:
                    query.arxiv_id = aid

        if not loc.get("is_oa"):
            continue
        source_obj = loc.get("source") or {}
        repo_name = (
            source_obj.get("display_name")
            or source_obj.get("host_organization_name")
            or "OpenAlex OA"
        )
        host_type = str(source_obj.get("type") or "repository")
        version = str(loc.get("version") or "unknown")
        license_str = loc.get("license") or loc.get("license_id")

        if pdf_url and pdf_url not in seen:
            seen.add(pdf_url)
            candidates.append(
                AccessCandidate(
                    provider="openalex",
                    url=pdf_url,
                    url_type="pdf",
                    oa_status=oa_status if oa_status != "closed" else "green",
                    version=version,
                    host_type=host_type,
                    license=license_str,
                    repository_name=str(repo_name),
                    is_direct_pdf=True,
                    notes="OpenAlex indexed OA PDF",
                )
            )
        if landing and landing not in seen:
            seen.add(landing)
            candidates.append(
                AccessCandidate(
                    provider="openalex",
                    url=landing,
                    url_type="landing_page",
                    oa_status=oa_status if oa_status != "closed" else "green",
                    version=version,
                    host_type=host_type,
                    license=license_str,
                    repository_name=str(repo_name),
                    is_direct_pdf=False,
                    notes="OpenAlex indexed OA landing page",
                )
            )

    oa_url = (oa_info.get("oa_url") or "").strip()
    if oa_info.get("is_oa") and oa_url and oa_url not in seen:
        seen.add(oa_url)
        is_pdf = oa_url.lower().endswith(".pdf") or "/pdf/" in oa_url.lower()
        candidates.append(
            AccessCandidate(
                provider="openalex",
                url=oa_url,
                url_type="pdf" if is_pdf else "landing_page",
                oa_status=oa_status,
                version="unknown",
                host_type="repository",
                repository_name="OpenAlex oa_url",
                is_direct_pdf=is_pdf,
                notes="OpenAlex top-level oa_url",
            )
        )

    return candidates


def resolve_openalex(
    query: PaperQuery,
    *,
    email: str | None = None,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Resolve legal OA locations via OpenAlex by DOI or title."""
    mailto = email or os.environ.get("UNPAYWALL_EMAIL") or DEFAULT_EMAIL
    if query.doi:
        encoded = urllib.parse.quote(f"https://doi.org/{query.doi}", safe="")
        params = urllib.parse.urlencode({"mailto": mailto})
        work = http_get_json(f"https://api.openalex.org/works/{encoded}?{params}", timeout=timeout)
        cands = parse_openalex_work(query, work)
        status = (work.get("open_access") or {}).get("oa_status") or "unknown"
        return cands, f"OpenAlex DOI match (oa_status={status}, {len(cands)} link(s))"

    if query.title:
        params = urllib.parse.urlencode(
            {"search": query.title, "per-page": "5", "mailto": mailto}
        )
        payload = http_get_json(f"https://api.openalex.org/works?{params}", timeout=timeout)
        for work in payload.get("results") or []:
            cand_title = work.get("display_name") or work.get("title") or ""
            if title_similarity(query.title, cand_title) >= 0.85:
                cands = parse_openalex_work(query, work)
                status = (work.get("open_access") or {}).get("oa_status") or "unknown"
                return cands, f"OpenAlex title match (oa_status={status}, {len(cands)} link(s))"
        return [], "No high-confidence OpenAlex title match"

    return [], "Skipped (no DOI or title)"
