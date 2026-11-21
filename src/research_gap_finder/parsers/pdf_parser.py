"""Local PDF text and metadata extraction with automatic backend selection.

Prefers `pypdf` if installed, falls back seamlessly to `pdftotext` (poppler),
and handles unreadable/scanned PDFs gracefully with clear diagnostics.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
from pathlib import Path

from ..models import Paper
from .sections import clean_extracted_text, split_academic_sections

_YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b")
_ARXIV_RE = re.compile(r"arXiv\s*:\s*(\d{4}\.\d{4,5}(?:v\d+)?)", re.IGNORECASE)


def pdf_backend_info() -> dict[str, bool | str]:
    """Inspect available PDF extraction backends on the current machine."""
    has_pypdf = False
    try:
        import pypdf  # noqa: F401

        has_pypdf = True
    except ImportError:
        pass

    pdftotext_path = shutil.which("pdftotext")
    pdfinfo_path = shutil.which("pdfinfo")

    if has_pypdf:
        preferred = "pypdf"
    elif pdftotext_path:
        preferred = "pdftotext"
    else:
        preferred = "none"

    return {
        "preferred": preferred,
        "pypdf": has_pypdf,
        "pdftotext": bool(pdftotext_path),
        "pdfinfo": bool(pdfinfo_path),
    }


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract raw text from a PDF file using pypdf or pdftotext."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    # 1. Try pypdf if available
    try:
        import pypdf

        reader = pypdf.PdfReader(str(path))
        pages: list[str] = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(page_text)
        extracted = "\n\n".join(pages).strip()
        if extracted:
            return extracted
    except ImportError:
        pass
    except Exception:
        # Fall through to pdftotext
        pass

    # 2. Try poppler's pdftotext CLI
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        result = subprocess.run(
            [pdftotext, "-nopgbrk", "-enc", "UTF-8", str(path), "-"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()

    raise RuntimeError(
        f"Unable to extract text from '{path.name}'. Install `pypdf` (`pip install pypdf`) "
        "or `poppler-utils` (`pdftotext`), or verify the PDF is not an image-only scan."
    )


def _extract_pdfinfo_metadata(pdf_path: Path) -> dict[str, str]:
    """Read title/author/creation year metadata via pdfinfo if available."""
    meta: dict[str, str] = {}
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        return meta
    try:
        result = subprocess.run(
            [pdfinfo, str(pdf_path)],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if result.returncode != 0:
            return meta
        for line in result.stdout.splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                meta[key.strip().lower()] = val.strip()
    except Exception:
        return meta
    return meta


def _guess_title_from_text(cleaned_text: str, fallback_stem: str) -> str:
    """Heuristically pick the paper title from the top lines of extracted PDF text."""
    lines = [ln.strip() for ln in cleaned_text.splitlines() if ln.strip()][:12]
    for line in lines:
        lowered = line.lower()
        if lowered.startswith(("arxiv:", "preprint", "published as", "proceedings of", "http", "doi:")):
            continue
        if len(line) >= 12 and len(line) <= 220 and not line.isdigit():
            return line
    return fallback_stem.replace("_", " ").replace("-", " ").strip()


def parse_pdf_paper(pdf_path: Path) -> Paper:
    """Parse a local PDF file into a normalized Paper record with split sections."""
    path = Path(pdf_path)
    raw_text = extract_pdf_text(path)
    cleaned = clean_extracted_text(raw_text)
    sections = split_academic_sections(cleaned)

    meta = _extract_pdfinfo_metadata(path)
    title = meta.get("title", "").strip()
    if not title or title.lower() in ("untitled", "document", path.stem.lower()):
        title = _guess_title_from_text(cleaned, path.stem)

    authors: list[str] = []
    if meta.get("author"):
        authors = [a.strip() for a in re.split(r"[;,]|\band\b", meta["author"]) if a.strip()]

    # Detect DOI and arXiv ID from top of paper
    head_snippet = cleaned[:3500]
    doi_match = _DOI_RE.search(head_snippet)
    doi = doi_match.group(1).rstrip(".,);") if doi_match else None

    arxiv_match = _ARXIV_RE.search(head_snippet)
    arxiv_id = arxiv_match.group(1) if arxiv_match else None

    # Infer year from filename, metadata, or header
    year: int | None = None
    for candidate in (path.stem, meta.get("creationdate", ""), head_snippet[:1000]):
        ym = _YEAR_RE.search(candidate)
        if ym:
            year = int(ym.group(1))
            break

    abstract = sections.get("abstract", "")
    digest = hashlib.sha1(f"pdf:{path.name}:{title.lower()}".encode("utf-8")).hexdigest()[:12]

    return Paper(
        paper_id=f"local-pdf-{digest}",
        title=title,
        authors=authors,
        year=year,
        venue="Local PDF",
        doi=doi,
        arxiv_id=arxiv_id,
        source="local",
        abstract=abstract,
        full_text=cleaned,
        sections=sections,
        local_path=str(path),
        has_full_text=bool(cleaned.strip()),
    )
