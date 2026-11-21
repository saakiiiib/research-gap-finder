"""OpenAIRE Graph API v1 provider for European and global repository OA deposits."""

from __future__ import annotations

import urllib.parse
from typing import Any

from ..http_client import http_get_json, is_likely_pdf_url
from ..models import AccessCandidate, PaperQuery

_NON_OA_AGGREGATOR_HOSTS = (
    "doi.org",
    "dx.doi.org",
    "pubmed.ncbi.nlm.nih.gov",
    "dblp.org",
    "worldcat.org",
)


def _is_likely_oa_repo_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    if any(host == blocked or host.endswith(f".{blocked}") for blocked in _NON_OA_AGGREGATOR_HOSTS):
        return False
    return True


def parse_openaire_payload(query: PaperQuery, payload: dict[str, Any]) -> list[AccessCandidate]:
    """Extract verified OPEN-access repository instances from OpenAIRE Graph v1."""
    candidates: list[AccessCandidate] = []
    seen: set[str] = set()

    for res in payload.get("results") or []:
        if not isinstance(res, dict):
            continue
        if not query.title and res.get("mainTitle"):
            query.title = str(res["mainTitle"]).strip()

        top_right = str((res.get("bestAccessRight") or {}).get("label") or "").upper()
        for inst in res.get("instances") or []:
            if not isinstance(inst, dict):
                continue
            inst_right = str((inst.get("accessRight") or {}).get("label") or "").upper()
            # Only treat explicitly OPEN instances (or repository URLs under OPEN records) as OA
            is_open_inst = inst_right == "OPEN" or (not inst_right and top_right == "OPEN")
            if not is_open_inst:
                continue
            hosted_by = ((inst.get("hostedBy") or {}).get("value") or "OpenAIRE Repository")
            for raw_url in inst.get("urls") or []:
                if not isinstance(raw_url, str):
                    continue
                url = raw_url.strip()
                if not url or url in seen or not _is_likely_oa_repo_url(url):
                    continue
                # If inst_right wasn't explicitly set, restrict to well-known OA repository hosts or direct PDFs
                if inst_right != "OPEN":
                    low = url.lower()
                    if not (
                        is_likely_pdf_url(url)
                        or any(
                            h in low
                            for h in (
                                "arxiv.org",
                                "hal.science",
                                "hal.archives-ouvertes.fr",
                                "zenodo.org",
                                "europepmc.org",
                                "pmc.ncbi.nlm.nih.gov",
                                "ncbi.nlm.nih.gov/pmc",
                                "biorxiv.org",
                                "medrxiv.org",
                                "osf.io",
                                "core.ac.uk",
                                "eprints",
                                "dspace",
                                "repository",
                                "handle.net",
                            )
                        )
                    ):
                        continue
                seen.add(url)
                is_pdf = is_likely_pdf_url(url)
                candidates.append(
                    AccessCandidate(
                        provider="openaire",
                        url=url,
                        url_type="pdf" if is_pdf else "landing_page",
                        oa_status="green",
                        version="unknown",
                        host_type="repository",
                        license=inst.get("license"),
                        repository_name=str(hosted_by),
                        is_direct_pdf=is_pdf,
                        notes=f"OpenAIRE Graph OPEN deposit ({hosted_by})",
                    )
                )

    return candidates


def resolve_openaire(
    query: PaperQuery,
    *,
    timeout: float = 18.0,
) -> tuple[list[AccessCandidate], str]:
    """Query OpenAIRE Graph API v1 by DOI (`pid`)."""
    if not query.doi:
        return [], "Skipped (requires DOI)"
    params = urllib.parse.urlencode({"pid": query.doi})
    url = f"https://api.openaire.eu/graph/v1/researchProducts?{params}"
    payload = http_get_json(url, timeout=timeout)
    cands = parse_openaire_payload(query, payload)
    if cands:
        return cands, f"OpenAIRE Graph returned {len(cands)} OPEN repository link(s)"
    return [], "OpenAIRE Graph returned no open repository links"
