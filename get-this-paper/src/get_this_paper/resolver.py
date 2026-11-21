"""Legal multi-source Route Ladder resolver for paywalled scholarly papers.

Walks strictly legal, authorized scholarly access routes in priority order:
  1. Metadata enrichment & OA/TDM discovery (Crossref)
  2. Green/Gold/Hybrid/Bronze Open Access resolvers (Unpaywall, OpenAlex, Europe PMC, Semantic Scholar)
  3. Legal preprint & repository aggregators (arXiv, CORE, OpenAIRE, DOAJ, Open Access Button)
  4. Optional user-configured institutional access links (EZproxy prefix / OpenURL base)
  5. Optional publisher TDM API hints & polite direct author-request email draft
"""

from __future__ import annotations

import os
import re
import time
import urllib.parse
from pathlib import Path
from typing import Iterable

from .http_client import (
    HttpRequestError,
    download_legal_oa_pdf,
    is_valid_http_url,
    normalize_arxiv_id,
    normalize_doi,
    normalize_pmcid,
)
from .models import AccessCandidate, PaperQuery, ProviderOutcome, ResolutionResult
from .providers import (
    DEFAULT_PROVIDERS,
    resolve_arxiv,
    resolve_core,
    resolve_crossref,
    resolve_doaj,
    resolve_europepmc,
    resolve_open_access_button,
    resolve_openaire,
    resolve_openalex,
    resolve_semantic_scholar,
    resolve_unpaywall,
)

_HIGH_RELIABILITY_OA_HOSTS = (
    "arxiv.org",
    "europepmc.org",
    "pmc.ncbi.nlm.nih.gov",
    "ncbi.nlm.nih.gov",
    "aclanthology.org",
    "zenodo.org",
    "hal.science",
    "hal.archives-ouvertes.fr",
    "biorxiv.org",
    "medrxiv.org",
    "osf.io",
)


def parse_paper_input(
    raw_input: str | None = None,
    *,
    doi: str | None = None,
    arxiv_id: str | None = None,
    pmcid: str | None = None,
    title: str | None = None,
) -> PaperQuery:
    """Parse a DOI, DOI URL, arXiv ID/URL, PMCID, or paper title into a `PaperQuery`."""
    raw = (raw_input or doi or arxiv_id or pmcid or title or "").strip()
    norm_doi = normalize_doi(doi)
    norm_arxiv = normalize_arxiv_id(arxiv_id)
    norm_pmcid = normalize_pmcid(pmcid)
    norm_title = (title or "").strip() or None

    if raw_input:
        probe = raw_input.strip()
        if not norm_doi:
            # Handle arXiv DOI prefix specially so both DOI and arXiv ID are captured
            m_arxiv_doi = re.search(r"10\.48550/arxiv\.([a-z0-9./-]+)", probe, re.IGNORECASE)
            if m_arxiv_doi:
                norm_doi = normalize_doi(probe)
                if not norm_arxiv:
                    norm_arxiv = normalize_arxiv_id(m_arxiv_doi.group(1))
            elif probe.lower().startswith(("10.", "doi:", "http://doi.org/", "https://doi.org/", "http://dx.doi.org/", "https://dx.doi.org/")):
                norm_doi = normalize_doi(probe)
        if not norm_arxiv and not norm_doi:
            norm_arxiv = normalize_arxiv_id(probe)
        if not norm_pmcid and not norm_doi and not norm_arxiv:
            if re.fullmatch(r"PMC\d+", probe, re.IGNORECASE):
                norm_pmcid = normalize_pmcid(probe)
        if not norm_doi and not norm_arxiv and not norm_pmcid and not norm_title:
            norm_title = probe

    canonical_url: str | None = None
    if norm_doi:
        canonical_url = f"https://doi.org/{norm_doi}"
    elif norm_arxiv:
        canonical_url = f"https://arxiv.org/abs/{norm_arxiv}"
    elif norm_pmcid:
        canonical_url = f"https://europepmc.org/article/PMC/{norm_pmcid}"

    return PaperQuery(
        raw_input=raw,
        doi=norm_doi,
        arxiv_id=norm_arxiv,
        pmcid=norm_pmcid,
        title=norm_title,
        canonical_url=canonical_url,
    )


def score_candidate(cand: AccessCandidate) -> int:
    """Assign a transparent quality score to rank legal OA access routes."""
    score = 0
    if cand.is_direct_pdf or cand.url_type == "pdf":
        score += 40
    elif cand.url_type == "xml":
        score += 22
    elif cand.url_type == "landing_page":
        score += 16

    version_scores = {
        "publishedversion": 30,
        "acceptedversion": 25,
        "submittedversion": 18,
        "unknown": 10,
    }
    score += version_scores.get((cand.version or "unknown").lower(), 10)

    oa_scores = {
        "diamond": 15,
        "gold": 15,
        "hybrid": 12,
        "green": 10,
        "preprint": 10,
        "bronze": 6,
    }
    score += oa_scores.get((cand.oa_status or "").lower(), 5)

    host = (urllib.parse.urlparse(cand.url).hostname or "").lower()
    if any(host == h or host.endswith(f".{h}") for h in _HIGH_RELIABILITY_OA_HOSTS):
        score += 8

    if cand.license:
        score += 3
    return score


def rank_and_deduplicate_candidates(candidates: list[AccessCandidate]) -> list[AccessCandidate]:
    """Deduplicate legal OA candidates by normalized URL and sort highest-value first."""
    best_by_url: dict[str, AccessCandidate] = {}
    for cand in candidates:
        if not is_valid_http_url(cand.url):
            continue
        cand.score = score_candidate(cand)
        key = cand.url.strip().rstrip("/")
        existing = best_by_url.get(key)
        if existing is None or cand.score > existing.score:
            best_by_url[key] = cand

    ranked = list(best_by_url.values())
    ranked.sort(
        key=lambda c: (
            -c.score,
            0 if c.is_direct_pdf else 1,
            c.provider,
            c.url,
        )
    )
    return ranked


def build_institutional_links(
    query: PaperQuery,
    *,
    ezproxy_prefix: str | None = None,
    openurl_base: str | None = None,
) -> list[AccessCandidate]:
    """Generate authorized library access links using the user's own institutional endpoints."""
    links: list[AccessCandidate] = []
    target_url = query.canonical_url or (f"https://doi.org/{query.doi}" if query.doi else None)

    prefix = (ezproxy_prefix or os.environ.get("EZPROXY_PREFIX") or "").strip()
    if prefix and target_url:
        if prefix.endswith(("url=", "qurl=")):
            proxied = f"{prefix}{urllib.parse.quote(target_url, safe='')}"
        elif "?" in prefix:
            sep = "" if prefix.endswith(("&", "?")) else "&"
            proxied = f"{prefix}{sep}url={urllib.parse.quote(target_url, safe='')}"
        else:
            proxied = f"{prefix.rstrip('/')}/login?url={urllib.parse.quote(target_url, safe='')}"
        links.append(
            AccessCandidate(
                provider="institutional_ezproxy",
                url=proxied,
                url_type="institutional_proxy",
                oa_status="institutional",
                version="publishedVersion",
                host_type="library_proxy",
                repository_name="Your University EZproxy",
                is_direct_pdf=False,
                score=0,
                notes="Requires your own institutional library login & subscription entitlement.",
            )
        )

    openurl = (openurl_base or os.environ.get("OPENURL_BASE") or "").strip()
    if openurl and (query.doi or query.title):
        params: dict[str, str] = {"ctx_ver": "Z39.88-2004", "rft_val_fmt": "info:ofi/fmt:kev:mtx:journal"}
        if query.doi:
            params["rft_id"] = f"info:doi/{query.doi}"
        if query.title:
            params["rft.atitle"] = query.title
        if query.year:
            params["rft.date"] = str(query.year)
        sep = "&" if "?" in openurl else "?"
        resolved_openurl = f"{openurl}{sep}{urllib.parse.urlencode(params)}"
        links.append(
            AccessCandidate(
                provider="institutional_openurl",
                url=resolved_openurl,
                url_type="institutional_proxy",
                oa_status="institutional",
                version="publishedVersion",
                host_type="library_proxy",
                repository_name="Your Library OpenURL / ILL Resolver",
                is_direct_pdf=False,
                score=0,
                notes="Checks your library's holdings and Interlibrary Loan (ILL) request form.",
            )
        )

    return links


def build_author_request_draft(query: PaperQuery, sender_name: str = "[Your Name]") -> str:
    """Create a polite, ready-to-send email requesting an author's legal copy / AAM."""
    paper_ref = query.title or query.raw_input
    year_str = f" ({query.year})" if query.year else ""
    venue_str = f" in {query.venue}" if query.venue else ""
    doi_line = f"DOI: https://doi.org/{query.doi}\n" if query.doi else ""
    lead_author = query.authors[0] if query.authors else "Author"

    return (
        f"Subject: Request for copy of your paper: {paper_ref}\n\n"
        f"Dear Dr. {lead_author},\n\n"
        f"I hope this message finds you well. I am currently conducting a literature review "
        f"and came across your article \"{paper_ref}\"{year_str}{venue_str}, which looks "
        f"directly relevant to my work.\n"
        f"{doi_line}\n"
        f"I do not currently have subscription access to this journal. If you are permitted "
        f"to share a personal copy or the Author Accepted Manuscript (AAM) for non-commercial "
        f"academic reading, I would be very grateful.\n\n"
        f"Thank you very much for your time and research.\n\n"
        f"Best regards,\n"
        f"{sender_name}\n"
    )


def _safe_filename(query: PaperQuery) -> str:
    stem = query.doi or query.arxiv_id or query.pmcid or query.title or "paper"
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
    return (cleaned[:96] or "paper") + ".pdf"


def resolve_paper(
    raw_input: str | None = None,
    *,
    doi: str | None = None,
    arxiv_id: str | None = None,
    pmcid: str | None = None,
    title: str | None = None,
    providers: Iterable[str] | None = None,
    email: str | None = None,
    ezproxy_prefix: str | None = None,
    openurl_base: str | None = None,
    download_dir: Path | None = None,
    include_author_draft: bool = False,
    timeout: float = 18.0,
) -> ResolutionResult:
    """Walk the legal Route Ladder to locate open-access or authorized copies of a paper."""
    query = parse_paper_input(
        raw_input, doi=doi, arxiv_id=arxiv_id, pmcid=pmcid, title=title
    )
    selected = list(providers) if providers is not None else list(DEFAULT_PROVIDERS)

    all_candidates: list[AccessCandidate] = []
    tdm_hints: list[str] = []
    outcomes: list[ProviderOutcome] = []

    for prov in selected:
        t0 = time.monotonic()
        try:
            cands: list[AccessCandidate] = []
            msg = ""
            if prov == "crossref":
                cands, hints, msg = resolve_crossref(query, timeout=timeout)
                tdm_hints.extend(hints)
            elif prov == "unpaywall":
                cands, msg = resolve_unpaywall(query, email=email, timeout=timeout)
            elif prov == "openalex":
                cands, msg = resolve_openalex(query, email=email, timeout=timeout)
            elif prov == "europepmc":
                cands, msg = resolve_europepmc(query, timeout=timeout)
            elif prov == "semantic_scholar":
                cands, msg = resolve_semantic_scholar(query, timeout=timeout)
            elif prov == "arxiv":
                cands, msg = resolve_arxiv(query, timeout=timeout)
            elif prov == "core":
                cands, msg = resolve_core(query, timeout=timeout)
            elif prov == "openaire":
                cands, msg = resolve_openaire(query, timeout=timeout)
            elif prov == "doaj":
                cands, msg = resolve_doaj(query, timeout=timeout)
            elif prov == "open_access_button":
                cands, msg = resolve_open_access_button(query, timeout=min(timeout, 12.0))
            else:
                outcomes.append(
                    ProviderOutcome(
                        provider=prov,
                        status="skipped",
                        message=f"Unknown provider '{prov}'",
                    )
                )
                continue

            elapsed = int((time.monotonic() - t0) * 1000)
            all_candidates.extend(cands)
            if cands:
                status = "found"
            elif msg.startswith("Skipped"):
                status = "skipped"
            elif msg.startswith(("Enriched", "Matched Crossref")):
                status = "enriched"
            else:
                status = "not_found"
            outcomes.append(
                ProviderOutcome(
                    provider=prov,
                    status=status,
                    candidates_found=len(cands),
                    elapsed_ms=elapsed,
                    message=msg,
                )
            )
        except HttpRequestError as exc:
            elapsed = int((time.monotonic() - t0) * 1000)
            if exc.status_code == 429:
                status = "rate_limited"
                hint = (
                    " (register a free key at https://core.ac.uk/services/api and set CORE_API_KEY)"
                    if prov == "core"
                    else (
                        " (set SEMANTIC_SCHOLAR_API_KEY for dedicated quota)"
                        if prov == "semantic_scholar"
                        else ""
                    )
                )
                msg = f"{exc}{hint}"
            elif exc.status_code == 404:
                status = "not_found"
                msg = f"Not indexed ({exc})"
            elif exc.status_code in {410, 502, 503, 504}:
                status = "unavailable"
                msg = str(exc)
            else:
                status = "error"
                msg = str(exc)
            outcomes.append(
                ProviderOutcome(
                    provider=prov,
                    status=status,
                    candidates_found=0,
                    elapsed_ms=elapsed,
                    message=msg,
                )
            )
        except Exception as exc:  # pragma: no cover - defensive guard
            elapsed = int((time.monotonic() - t0) * 1000)
            outcomes.append(
                ProviderOutcome(
                    provider=prov,
                    status="error",
                    candidates_found=0,
                    elapsed_ms=elapsed,
                    message=f"{type(exc).__name__}: {exc}",
                )
            )

    ranked = rank_and_deduplicate_candidates(all_candidates)
    best = ranked[0] if ranked else None
    inst_links = build_institutional_links(
        query, ezproxy_prefix=ezproxy_prefix, openurl_base=openurl_base
    )

    downloaded_path: str | None = None
    download_err: str | None = None
    if download_dir is not None and ranked:
        dest = Path(download_dir) / _safe_filename(query)
        errors: list[str] = []
        # Try direct PDFs first, then OA landing pages via citation_pdf_url discovery
        ordered_dl = [c for c in ranked if c.is_direct_pdf] + [
            c for c in ranked if not c.is_direct_pdf and c.url_type == "landing_page"
        ]
        for cand in ordered_dl[:6]:
            try:
                saved_path, _ = download_legal_oa_pdf(cand.url, dest, timeout=max(timeout, 25.0))
                downloaded_path = str(saved_path)
                break
            except Exception as exc:
                errors.append(f"{cand.provider} ({cand.url}): {exc}")
        if not downloaded_path and errors:
            download_err = "Could not download a verified PDF from OA candidates: " + "; ".join(errors[:3])

    author_draft: str | None = None
    if include_author_draft or not ranked:
        author_draft = build_author_request_draft(query)

    return ResolutionResult(
        query=query,
        oa_found=bool(ranked),
        best_candidate=best,
        candidates=ranked,
        institutional_links=inst_links,
        tdm_hints=list(dict.fromkeys(tdm_hints)),
        provider_outcomes=outcomes,
        downloaded_pdf_path=downloaded_path,
        download_error=download_err,
        author_request_draft=author_draft,
    )
