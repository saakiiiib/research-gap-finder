"""Semantic Scholar Academic Graph API provider for OA PDFs and ID cross-linking."""

from __future__ import annotations

import os
import urllib.parse
from typing import Any

from ..http_client import (
    HttpRequestError,
    http_get_json,
    normalize_arxiv_id,
    normalize_doi,
    normalize_pmcid,
    title_similarity,
)
from ..models import AccessCandidate, PaperQuery

_S2_FIELDS = "paperId,title,year,venue,authors,externalIds,isOpenAccess,openAccessPdf,url"


def parse_semantic_scholar_paper(query: PaperQuery, item: dict[str, Any]) -> list[AccessCandidate]:
    """Parse Semantic Scholar paper object, enriching IDs and extracting openAccessPdf."""
    if not query.title and item.get("title"):
        query.title = str(item["title"]).strip()
    if query.year is None and isinstance(item.get("year"), int):
        query.year = item["year"]
    if not query.venue and item.get("venue"):
        query.venue = str(item["venue"]).strip()
    if not query.authors and isinstance(item.get("authors"), list):
        names = [str(a.get("name") or "").strip() for a in item["authors"] if isinstance(a, dict) and a.get("name")]
        if names:
            query.authors = names

    ext = item.get("externalIds") or {}
    if not query.doi and ext.get("DOI"):
        query.doi = normalize_doi(str(ext["DOI"]))
    if not query.arxiv_id and ext.get("ArXiv"):
        query.arxiv_id = normalize_arxiv_id(str(ext["ArXiv"]))
    if not query.pmcid and ext.get("PubMedCentral"):
        query.pmcid = normalize_pmcid(f"PMC{ext['PubMedCentral']}")
    if not query.pmid and ext.get("PubMed"):
        query.pmid = str(ext["PubMed"])

    candidates: list[AccessCandidate] = []
    oa_pdf = item.get("openAccessPdf") or {}
    pdf_url = (oa_pdf.get("url") or "").strip()
    oa_status = str(oa_pdf.get("status") or ("green" if item.get("isOpenAccess") else "open_access")).lower()
    if pdf_url:
        candidates.append(
            AccessCandidate(
                provider="semantic_scholar",
                url=pdf_url,
                url_type="pdf",
                oa_status=oa_status,
                version="unknown",
                host_type="repository" if "arxiv.org" in pdf_url.lower() or "pmc" in pdf_url.lower() else "publisher",
                license=oa_pdf.get("license"),
                repository_name="Semantic Scholar openAccessPdf",
                is_direct_pdf=True,
                notes=f"Semantic Scholar OA PDF (status={oa_status})",
            )
        )

    # If S2 reveals an ACL Anthology ID, surface its legal OA PDF directly
    acl_id = (ext.get("ACL") or "").strip()
    if acl_id:
        acl_pdf = f"https://aclanthology.org/{acl_id}.pdf"
        if acl_pdf != pdf_url:
            candidates.append(
                AccessCandidate(
                    provider="semantic_scholar",
                    url=acl_pdf,
                    url_type="pdf",
                    oa_status="diamond",
                    version="publishedVersion",
                    host_type="publisher",
                    repository_name="ACL Anthology",
                    is_direct_pdf=True,
                    notes=f"Cross-linked via Semantic Scholar ACL ID ({acl_id})",
                )
            )

    return candidates


def resolve_semantic_scholar(
    query: PaperQuery,
    *,
    api_key: str | None = None,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Query Semantic Scholar Graph API by DOI, arXiv ID, or title."""
    key = api_key or os.environ.get("SEMANTIC_SCHOLAR_API_KEY")
    headers = {"x-api-key": key} if key else None

    lookup_id: str | None = None
    if query.doi:
        lookup_id = f"DOI:{query.doi}"
    elif query.arxiv_id:
        lookup_id = f"ARXIV:{query.arxiv_id}"

    if lookup_id:
        encoded = urllib.parse.quote(lookup_id, safe=":")
        params = urllib.parse.urlencode({"fields": _S2_FIELDS})
        url = f"https://api.semanticscholar.org/graph/v1/paper/{encoded}?{params}"
        try:
            item = http_get_json(url, timeout=timeout, headers=headers)
            cands = parse_semantic_scholar_paper(query, item)
            if cands:
                return cands, f"Semantic Scholar match via {lookup_id} ({len(cands)} PDF link(s))"
            return [], f"Semantic Scholar matched {lookup_id} (no openAccessPdf listed)"
        except HttpRequestError as exc:
            if exc.status_code != 404 or not query.title:
                raise

    if query.title:
        params = urllib.parse.urlencode(
            {"query": query.title, "limit": "3", "fields": _S2_FIELDS}
        )
        url = f"https://api.semanticscholar.org/graph/v1/paper/search?{params}"
        payload = http_get_json(url, timeout=timeout, headers=headers)
        for item in payload.get("data") or []:
            if title_similarity(query.title, item.get("title") or "") >= 0.85:
                cands = parse_semantic_scholar_paper(query, item)
                if cands:
                    return cands, f"Semantic Scholar title match ({len(cands)} PDF link(s))"
                return [], "Semantic Scholar matched title (no openAccessPdf listed)"
        return [], "No high-confidence Semantic Scholar title match"

    return [], "Skipped (no DOI, arXiv ID, or title)"
