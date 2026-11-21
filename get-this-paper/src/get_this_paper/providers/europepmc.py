"""Europe PMC REST API provider for biomedical & life-science Open Access full texts."""

from __future__ import annotations

import urllib.parse
from typing import Any

from ..http_client import http_get_json, normalize_doi, normalize_pmcid, title_similarity
from ..models import AccessCandidate, PaperQuery


def parse_europepmc_result(query: PaperQuery, item: dict[str, Any]) -> list[AccessCandidate]:
    """Extract verified OA PDF, XML, and landing-page links from a Europe PMC record."""
    if not query.doi and item.get("doi"):
        query.doi = normalize_doi(item.get("doi"))
    if not query.pmcid and item.get("pmcid"):
        query.pmcid = normalize_pmcid(str(item["pmcid"]))
    if not query.pmid and item.get("pmid"):
        query.pmid = str(item["pmid"])
    if not query.title and item.get("title"):
        query.title = str(item["title"]).strip().rstrip(".")

    candidates: list[AccessCandidate] = []
    seen: set[str] = set()
    pmcid = normalize_pmcid(item.get("pmcid")) or query.pmcid
    is_oa_flag = str(item.get("isOpenAccess") or "").upper() == "Y"

    # Canonical Europe PMC PDF render + full-text XML URLs when PMCID is Open Access
    if pmcid and is_oa_flag:
        pdf_render = f"https://europepmc.org/articles/{pmcid}?pdf=render"
        seen.add(pdf_render)
        candidates.append(
            AccessCandidate(
                provider="europepmc",
                url=pdf_render,
                url_type="pdf",
                oa_status="green",
                version="publishedVersion",
                host_type="repository",
                repository_name="Europe PMC / PubMed Central",
                is_direct_pdf=True,
                notes=f"Direct Europe PMC PDF render for {pmcid}",
            )
        )
        xml_url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
        seen.add(xml_url)
        candidates.append(
            AccessCandidate(
                provider="europepmc",
                url=xml_url,
                url_type="xml",
                oa_status="green",
                version="publishedVersion",
                host_type="repository",
                repository_name="Europe PMC JATS XML",
                is_direct_pdf=False,
                notes=f"Full-text JATS XML for {pmcid}",
            )
        )

    for ft in (item.get("fullTextUrlList") or {}).get("fullTextUrl") or []:
        url = (ft.get("url") or "").strip()
        if not url or url in seen:
            continue
        avail_code = str(ft.get("availabilityCode") or "").upper()
        avail_text = str(ft.get("availability") or "").lower()
        # Strictly exclude subscription-only links (availabilityCode == 'S')
        if avail_code not in {"OA", "F"} and "open access" not in avail_text and "free" not in avail_text:
            continue
        doc_style = str(ft.get("documentStyle") or "").lower()
        site = str(ft.get("site") or "Europe PMC")
        is_pdf = doc_style == "pdf" or url.lower().endswith(".pdf")
        seen.add(url)
        candidates.append(
            AccessCandidate(
                provider="europepmc",
                url=url,
                url_type="pdf" if is_pdf else "landing_page",
                oa_status="gold" if avail_code == "OA" else "green",
                version="publishedVersion" if site in {"Europe_PMC", "PMC"} else "unknown",
                host_type="repository",
                repository_name=site,
                is_direct_pdf=is_pdf,
                notes=f"Europe PMC {ft.get('availability') or avail_code} ({doc_style or 'web'})",
            )
        )

    return candidates


def resolve_europepmc(
    query: PaperQuery,
    *,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Query Europe PMC by DOI, PMCID, or exact title."""
    search_q: str | None = None
    mode = ""
    if query.doi:
        search_q = f'DOI:"{query.doi}"'
        mode = "DOI"
    elif query.pmcid:
        search_q = f"PMCID:{query.pmcid}"
        mode = "PMCID"
    elif query.title:
        clean_t = query.title.replace('"', " ").strip()
        search_q = f'TITLE:"{clean_t}"'
        mode = "title"
    else:
        return [], "Skipped (no DOI, PMCID, or title)"

    params = urllib.parse.urlencode(
        {"query": search_q, "format": "json", "pageSize": "5", "resultType": "core"}
    )
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    payload = http_get_json(url, timeout=timeout)
    results = (payload.get("resultList") or {}).get("result") or []

    for item in results:
        if mode == "title" and query.title:
            if title_similarity(query.title, item.get("title") or "") < 0.85:
                continue
        cands = parse_europepmc_result(query, item)
        if cands:
            return cands, f"Europe PMC {mode} match ({len(cands)} OA link(s))"
        return [], f"Europe PMC {mode} matched record, but no OA full text listed"

    return [], f"No Europe PMC record for {mode}"
