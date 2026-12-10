"""Shared HTTP client, retry helpers, and paper deduplication utilities."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .. import __version__
from ..models import Paper
from ..normalize import normalize_title_for_dedup

DEFAULT_USER_AGENT = (
    f"research-gap-finder/{__version__} "
    "(+https://github.com/saakiiiib/research-gap-finder; mailto:research-gap-finder@users.noreply.github.com)"
)


class SourceFetchError(RuntimeError):
    """Raised when an upstream academic API fails."""


def _parse_retry_after(exc: urllib.error.HTTPError, default_seconds: float) -> float:
    """Parse numeric Retry-After header safely, bounded to avoid hanging requests."""
    raw = exc.headers.get("Retry-After") if exc.headers else None
    if raw:
        try:
            return min(max(float(raw.strip()), 0.5), 5.0)
        except ValueError:
            pass
    return default_seconds


def http_get_bytes(
    url: str,
    timeout: float = 20.0,
    retries: int = 2,
    headers: dict[str, str] | None = None,
) -> bytes:
    """Perform a polite GET request with Retry-After / exponential backoff on transient failures."""
    req_headers = {"User-Agent": DEFAULT_USER_AGENT}
    if headers:
        req_headers.update(headers)

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code == 429:
                if attempt < retries:
                    time.sleep(_parse_retry_after(exc, 1.5 * (attempt + 1)))
                    continue
                raise SourceFetchError(f"HTTP 429 rate-limited by {url}") from exc
            if 500 <= exc.code < 600 and attempt < retries:
                time.sleep(_parse_retry_after(exc, 1.0 * (attempt + 1)))
                continue
            raise SourceFetchError(f"HTTP {exc.code} from {url}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
                continue
            raise SourceFetchError(f"Network error fetching {url}: {exc}") from exc

    raise SourceFetchError(f"Failed to fetch {url}: {last_err}")


def http_get_json(url: str, timeout: float = 20.0, retries: int = 2) -> Any:
    """GET and decode a JSON payload."""
    raw = http_get_bytes(url, timeout=timeout, retries=retries, headers={"Accept": "application/json"})
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        raise SourceFetchError(f"Invalid JSON from {url}: {exc}") from exc


def download_pdf(pdf_url: str, dest_path: Path, timeout: float = 30.0) -> Path:
    """Download an open-access PDF to `dest_path` and verify PDF magic bytes."""
    data = http_get_bytes(pdf_url, timeout=timeout, retries=1)
    if not data.startswith(b"%PDF"):
        raise SourceFetchError(f"URL did not return a valid PDF document: {pdf_url}")
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_bytes(data)
    return dest_path


def normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    cleaned = doi.strip()
    cleaned = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^doi:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip().rstrip(".,);")
    return cleaned.lower() or None


def normalize_arxiv_id(arxiv_id: str | None) -> str | None:
    if not arxiv_id:
        return None
    cleaned = arxiv_id.strip()
    cleaned = re.sub(r"^https?://arxiv\.org/(?:abs|pdf)/", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^arxiv:", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\.pdf$", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"v\d+$", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip().lower() or None


def _norm_title_key(title: str) -> str:
    return normalize_title_for_dedup(title)


def _merge_paper_pair(primary: Paper, secondary: Paper) -> Paper:
    """Merge metadata from `secondary` into `primary`, preferring richer text/metadata."""
    if secondary.has_full_text and not primary.has_full_text:
        primary, secondary = secondary, primary
    elif not primary.has_full_text and not secondary.has_full_text:
        if len(secondary.abstract) > len(primary.abstract):
            primary, secondary = secondary, primary

    if not primary.authors and secondary.authors:
        primary.authors = list(secondary.authors)
    if primary.year is None and secondary.year is not None:
        primary.year = secondary.year
    if not primary.venue and secondary.venue:
        primary.venue = secondary.venue
    if not primary.doc_type and secondary.doc_type:
        primary.doc_type = secondary.doc_type
    if not primary.doi and secondary.doi:
        primary.doi = secondary.doi
    if not primary.arxiv_id and secondary.arxiv_id:
        primary.arxiv_id = secondary.arxiv_id
    if not primary.url and secondary.url:
        primary.url = secondary.url
    if not primary.pdf_url and secondary.pdf_url:
        primary.pdf_url = secondary.pdf_url
    if not primary.abstract and secondary.abstract:
        primary.abstract = secondary.abstract
        if "abstract" not in primary.sections:
            primary.sections["abstract"] = secondary.abstract
    if primary.citations is None and secondary.citations is not None:
        primary.citations = secondary.citations
    elif primary.citations is not None and secondary.citations is not None:
        primary.citations = max(primary.citations, secondary.citations)

    if secondary.concepts:
        existing = {c.lower() for c in primary.concepts}
        for concept in secondary.concepts:
            if concept.lower() not in existing:
                primary.concepts.append(concept)
                existing.add(concept.lower())

    return primary


def deduplicate_papers(papers: list[Paper]) -> list[Paper]:
    """Deduplicate papers across APIs and local files by DOI, arXiv ID, or normalized title."""
    deduped: list[Paper] = []
    by_doi: dict[str, int] = {}
    by_arxiv: dict[str, int] = {}
    by_title: dict[str, int] = {}

    for paper in papers:
        doi_key = normalize_doi(paper.doi)
        arxiv_key = normalize_arxiv_id(paper.arxiv_id)
        title_key = _norm_title_key(paper.title)

        match_idx: int | None = None
        if doi_key and doi_key in by_doi:
            match_idx = by_doi[doi_key]
        elif arxiv_key and arxiv_key in by_arxiv:
            match_idx = by_arxiv[arxiv_key]
        elif title_key and len(title_key) >= 12 and title_key in by_title:
            match_idx = by_title[title_key]

        if match_idx is not None:
            merged = _merge_paper_pair(deduped[match_idx], paper)
            deduped[match_idx] = merged
            m_doi = normalize_doi(merged.doi)
            m_arxiv = normalize_arxiv_id(merged.arxiv_id)
            m_title = _norm_title_key(merged.title)
            if m_doi:
                by_doi[m_doi] = match_idx
            if m_arxiv:
                by_arxiv[m_arxiv] = match_idx
            if m_title and len(m_title) >= 12:
                by_title[m_title] = match_idx
        else:
            idx = len(deduped)
            deduped.append(paper)
            if doi_key:
                by_doi[doi_key] = idx
            if arxiv_key:
                by_arxiv[arxiv_key] = idx
            if title_key and len(title_key) >= 12:
                by_title[title_key] = idx

    return deduped
