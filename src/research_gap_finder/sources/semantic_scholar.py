"""Optional Semantic Scholar zero-API-key client with graceful rate-limit handling."""

from __future__ import annotations

import urllib.parse

from ..models import Paper
from ..parsers.sections import clean_extracted_text
from .base import http_get_json, normalize_arxiv_id, normalize_doi


def search_semantic_scholar(
    query: str,
    limit: int = 20,
    year_from: int | None = None,
    year_to: int | None = None,
) -> list[Paper]:
    """Search Semantic Scholar Graph API (unauthenticated, subject to public rate limits)."""
    fields = "paperId,title,abstract,year,venue,authors,citationCount,externalIds,openAccessPdf,fieldsOfStudy,url"
    params: dict[str, str] = {
        "query": query,
        "limit": str(max(1, min(limit, 100))),
        "fields": fields,
    }
    if year_from is not None or year_to is not None:
        start = str(year_from) if year_from else ""
        end = str(year_to) if year_to else ""
        params["year"] = f"{start}-{end}"

    url = f"https://api.semanticscholar.org/graph/v1/paper/search?{urllib.parse.urlencode(params)}"
    payload = http_get_json(url, timeout=20.0, retries=1)

    papers: list[Paper] = []
    for item in payload.get("data") or []:
        title = (item.get("title") or "").strip()
        if not title:
            continue
        authors = [a.get("name", "").strip() for a in (item.get("authors") or []) if a.get("name")]
        ext = item.get("externalIds") or {}
        doi = normalize_doi(ext.get("DOI"))
        arxiv_id = normalize_arxiv_id(ext.get("ArXiv"))
        abstract = clean_extracted_text(item.get("abstract") or "")
        oa_pdf = (item.get("openAccessPdf") or {}).get("url")
        fields_of_study = [f for f in (item.get("fieldsOfStudy") or []) if isinstance(f, str)]

        papers.append(
            Paper(
                paper_id=f"s2-{item.get('paperId', '')[:16]}",
                title=title,
                authors=authors,
                year=item.get("year") if isinstance(item.get("year"), int) else None,
                venue=item.get("venue") or "",
                doi=doi,
                arxiv_id=arxiv_id,
                url=item.get("url"),
                pdf_url=oa_pdf,
                source="s2",
                abstract=abstract,
                sections={"abstract": abstract} if abstract else {},
                concepts=fields_of_study[:8],
                citations=item.get("citationCount"),
                has_full_text=False,
            )
        )
    return papers[:limit]
