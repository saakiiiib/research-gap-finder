"""Zero-dependency polite HTTP helpers, identifier normalizers, and OA PDF downloader."""

from __future__ import annotations

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_EMAIL = "get-this-paper@users.noreply.github.com"
DEFAULT_USER_AGENT = (
    "get-this-paper/0.1 (+https://github.com/saakiiiib/research-gap-finder; "
    f"mailto:{DEFAULT_EMAIL})"
)

_DOI_PREFIX_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)
_DOI_EXTRACT_RE = re.compile(r"(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)")
_ARXIV_PREFIX_RE = re.compile(
    r"^(?:https?://(?:export\.)?arxiv\.org/(?:abs|pdf|html)/|arxiv:\s*)", re.IGNORECASE
)
_ARXIV_NEW_RE = re.compile(r"^(\d{4}\.\d{4,5})(?:v\d+)?$", re.IGNORECASE)
_ARXIV_OLD_RE = re.compile(r"^([a-z-]+(?:\.[a-z-]+)?/\d{7})(?:v\d+)?$", re.IGNORECASE)
_META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(
    r'([a-zA-Z0-9_:-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))'
)


class HttpRequestError(RuntimeError):
    """Structured HTTP error with status code metadata."""

    def __init__(self, message: str, status_code: int | None = None, url: str = "") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.url = url


def normalize_doi(raw: str | None) -> str | None:
    """Normalize a DOI string or doi.org URL into canonical lowercase form."""
    if not raw:
        return None
    text = raw.strip()
    cleaned = _DOI_PREFIX_RE.sub("", text).strip()
    match = _DOI_EXTRACT_RE.search(cleaned)
    if not match:
        return None
    doi = match.group(1).rstrip(".,;)>]}")
    return doi.lower() or None


def normalize_arxiv_id(raw: str | None) -> str | None:
    """Normalize an arXiv identifier or arxiv.org URL (stripping version suffix)."""
    if not raw:
        return None
    text = raw.strip()
    cleaned = _ARXIV_PREFIX_RE.sub("", text).strip()
    cleaned = re.sub(r"\.pdf$", "", cleaned, flags=re.IGNORECASE).strip()
    m_new = _ARXIV_NEW_RE.match(cleaned)
    if m_new:
        return m_new.group(1).lower()
    m_old = _ARXIV_OLD_RE.match(cleaned)
    if m_old:
        return m_old.group(1).lower()
    return None


def normalize_pmcid(raw: str | None) -> str | None:
    """Normalize a PubMed Central identifier (e.g., PMC1234567)."""
    if not raw:
        return None
    m = re.search(r"(PMC\d+)", raw.strip(), re.IGNORECASE)
    return m.group(1).upper() if m else None


def title_similarity(title_a: str, title_b: str) -> float:
    """Compute a conservative normalized token Jaccard similarity between two titles."""
    tokens_a = set(re.findall(r"[a-z0-9]{2,}", (title_a or "").lower()))
    tokens_b = set(re.findall(r"[a-z0-9]{2,}", (title_b or "").lower()))
    if not tokens_a or not tokens_b:
        return 0.0
    if re.sub(r"[^a-z0-9]+", "", (title_a or "").lower()) == re.sub(
        r"[^a-z0-9]+", "", (title_b or "").lower()
    ):
        return 1.0
    overlap = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    return overlap / union if union else 0.0


def _extract_surnames(authors: list[str]) -> set[str]:
    surnames: set[str] = set()
    for raw in authors or []:
        cleaned = (raw or "").strip()
        if not cleaned:
            continue
        if "," in cleaned:
            part = cleaned.split(",", 1)[0]
        else:
            tokens = cleaned.split()
            part = tokens[-1] if tokens else ""
        norm = re.sub(r"[^a-z0-9]+", "", part.lower())
        if len(norm) >= 2:
            surnames.add(norm)
    return surnames


def authors_overlap(authors_a: list[str], authors_b: list[str]) -> bool:
    """Return True if two author lists share at least one normalized surname."""
    set_a = _extract_surnames(authors_a)
    set_b = _extract_surnames(authors_b)
    if not set_a or not set_b:
        return False
    return bool(set_a & set_b)


def is_likely_pdf_url(url: str) -> bool:
    """Detect direct PDF URLs across standard OA repositories (including HAL /document and PMC render)."""
    low = (url or "").strip().lower()
    if not low:
        return False
    if low.endswith(".pdf") or "/pdf/" in low or "pdf=render" in low or "blobtype=pdf" in low:
        return True
    parsed = urllib.parse.urlparse(low)
    host = parsed.hostname or ""
    path = parsed.path or ""
    if (host.endswith("hal.science") or host.endswith("hal.archives-ouvertes.fr")) and path.rstrip("/").endswith("/document"):
        return True
    return False


def is_valid_http_url(url: str | None) -> bool:
    """Return True if `url` is a clean, single HTTP(S) URL with a hostname and no whitespace."""
    if not url or not isinstance(url, str):
        return False
    cleaned = url.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return False
    parsed = urllib.parse.urlparse(cleaned)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc) and "." in parsed.netloc


def http_get_bytes(
    url: str,
    timeout: float = 18.0,
    retries: int = 1,
    headers: dict[str, str] | None = None,
    user_agent: str = DEFAULT_USER_AGENT,
) -> tuple[bytes, dict[str, str], str]:
    """Perform a polite HTTP GET and return `(body_bytes, lower_headers, final_url)`."""
    req_headers = {"User-Agent": user_agent}
    if headers:
        req_headers.update(headers)

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                final_url = resp.geturl() or url
                return body, resp_headers, final_url
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code == 429:
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise HttpRequestError(
                    f"HTTP 429 Too Many Requests from {url}",
                    status_code=429,
                    url=url,
                ) from exc
            if 500 <= exc.code < 600 and attempt < retries:
                time.sleep(1.0 * (attempt + 1))
                continue
            raise HttpRequestError(
                f"HTTP {exc.code} {exc.reason} from {url}",
                status_code=exc.code,
                url=url,
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(0.75 * (attempt + 1))
                continue
            raise HttpRequestError(
                f"Network error fetching {url}: {exc}",
                status_code=None,
                url=url,
            ) from exc

    raise HttpRequestError(f"Failed fetching {url}: {last_err}", status_code=None, url=url)


def http_get_json(
    url: str,
    timeout: float = 18.0,
    retries: int = 1,
    headers: dict[str, str] | None = None,
    user_agent: str = DEFAULT_USER_AGENT,
) -> Any:
    """GET and decode a JSON response."""
    merged = {"Accept": "application/json"}
    if headers:
        merged.update(headers)
    body, _, _ = http_get_bytes(
        url,
        timeout=timeout,
        retries=retries,
        headers=merged,
        user_agent=user_agent,
    )
    try:
        return json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        raise HttpRequestError(
            f"Invalid JSON payload from {url}: {exc}",
            status_code=None,
            url=url,
        ) from exc


def extract_citation_pdf_url(html_text: str, base_url: str) -> str | None:
    """Extract standard Highwire/Scholar `<meta name="citation_pdf_url">` from an OA repository page."""
    for tag in _META_TAG_RE.findall(html_text or ""):
        attrs: dict[str, str] = {}
        for key, v1, v2, v3 in _ATTR_RE.findall(tag):
            attrs[key.lower()] = html.unescape(v1 or v2 or v3)
        name = (attrs.get("name") or attrs.get("property") or "").strip().lower()
        if name == "citation_pdf_url" and attrs.get("content"):
            return urllib.parse.urljoin(base_url, attrs["content"].strip())
    return None


def download_legal_oa_pdf(
    url: str,
    dest_path: Path,
    timeout: float = 30.0,
    allow_meta_pdf_discovery: bool = True,
    user_agent: str = DEFAULT_USER_AGENT,
) -> tuple[Path, str]:
    """Download a verified legal OA PDF (checking `%PDF` magic bytes).

    If `url` is an open-access repository landing page (e.g., HAL, DSpace, Zenodo)
    that returns HTML containing a standard `<meta name="citation_pdf_url">` tag,
    follows that single repository PDF link and verifies `%PDF` magic bytes.
    """
    body, headers, final_url = http_get_bytes(
        url,
        timeout=timeout,
        retries=1,
        headers={"Accept": "application/pdf, text/html;q=0.8, */*;q=0.5"},
        user_agent=user_agent,
    )
    if body.startswith(b"%PDF"):
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        dest_path.write_bytes(body)
        return dest_path, final_url

    content_type = headers.get("content-type", "").lower()
    if allow_meta_pdf_discovery and ("html" in content_type or body[:256].lstrip().startswith(b"<")):
        html_text = body.decode("utf-8", errors="replace")
        pdf_link = extract_citation_pdf_url(html_text, final_url)
        if pdf_link and pdf_link != final_url:
            pdf_bytes, _, resolved_pdf_url = http_get_bytes(
                pdf_link,
                timeout=timeout,
                retries=1,
                headers={"Accept": "application/pdf, */*;q=0.5"},
                user_agent=user_agent,
            )
            if pdf_bytes.startswith(b"%PDF"):
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                dest_path.write_bytes(pdf_bytes)
                return dest_path, resolved_pdf_url

    raise HttpRequestError(
        f"Response from {final_url} was not a PDF document (content-type={content_type or 'unknown'})",
        status_code=None,
        url=final_url,
    )
