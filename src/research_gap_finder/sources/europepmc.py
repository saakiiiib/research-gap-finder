"""Europe PMC zero-API-key client for biomedical and life-science papers."""

from __future__ import annotations

import hashlib
import urllib.parse

from ..models import Paper
from ..parsers.sections import clean_extracted_text
from .base import http_get_json, normalize_doi


def search_europepmc(
    query: str,
    limit: int = 20,
    year_from: int | None = None,
    year_to: int | None = None,
) -> list[Paper]:
    """Search Europe PMC articles (no API key required)."""
    q = query
    if year_from is not None or year_to is not None:
        start = year_from or 1900
        end = year_to or 2100
        q = f"({query}) AND (PUB_YEAR:[{start} TO {end}])"

    params = urllib.parse.urlencode(
        {
            "query": q,
            "format": "json",
            "pageSize": str(max(1, min(limit, 100))),
            "resultType": "core",
        }
    )
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    payload = http_get_json(url, timeout=20.0)
    results = (payload.get("resultList") or {}).get("result") or []

    papers: list[Paper] = []
    for item in results:
        title = (item.get("title") or "").strip().rstrip(".")
        if not title:
            continue
        author_str = item.get("authorString") or ""
        authors = [a.strip() for a in author_str.split(",") if a.strip()]
        pub_year = item.get("pubYear")
        year = int(pub_year) if isinstance(pub_year, str) and pub_year.isdigit() else None
        doi = normalize_doi(item.get("doi"))
        abstract = clean_extracted_text(item.get("abstractText") or "")
        pmid = item.get("pmid") or item.get("pmcid") or hashlib.sha1(title.encode()).hexdigest()[:12]
        url_link = f"https://doi.org/{doi}" if doi else f"https://europepmc.org/article/MED/{pmid}"

        pdf_url: str | None = None
        for ft in (item.get("fullTextUrlList") or {}).get("fullTextUrl") or []:
            if (ft.get("documentStyle") or "").lower() == "pdf" and ft.get("url"):
                pdf_url = ft["url"]
                break

        keywords: list[str] = []
        kw_list = (item.get("keywordList") or {}).get("keyword") or []
        for kw in kw_list:
            if isinstance(kw, str) and kw.strip():
                keywords.append(kw.strip())

        papers.append(
            Paper(
                paper_id=f"europepmc-{pmid}",
                title=title,
                authors=authors,
                year=year,
                venue=(item.get("journalInfo") or {}).get("journal", {}).get("title", ""),
                doi=doi,
                url=url_link,
                pdf_url=pdf_url,
                source="europepmc",
                abstract=abstract,
                sections={"abstract": abstract} if abstract else {},
                concepts=keywords[:8],
                citations=item.get("citedByCount"),
                has_full_text=False,
            )
        )
    return papers[:limit]
