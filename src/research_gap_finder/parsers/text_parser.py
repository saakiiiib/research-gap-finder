"""Parsers for local non-PDF paper files (.txt, .md, .bib, .json)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ..models import Paper
from .pdf_parser import parse_pdf_paper
from .sections import clean_extracted_text, split_academic_sections

_YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
_BIB_ENTRY_RE = re.compile(r"@\w+\s*\{\s*([^,]+),([\s\S]*?)\n\}", re.MULTILINE)
_BIB_FIELD_RE = re.compile(r"(\w+)\s*=\s*(?:\{([\s\S]*?)\}|\"([\s\S]*?)\"|(\d+))\s*,?")


def _parse_markdown_or_text(path: Path) -> list[Paper]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    cleaned = clean_extracted_text(raw)
    if not cleaned:
        return []

    # Parse optional YAML-like key: value header lines at top
    title = ""
    authors: list[str] = []
    year: int | None = None
    doi: str | None = None
    venue = "Local Text"

    for line in cleaned.splitlines()[:15]:
        if line.startswith("# "):
            title = line[2:].strip()
            break
        lower = line.lower()
        if lower.startswith("title:"):
            title = line.split(":", 1)[1].strip()
        elif lower.startswith("authors:") or lower.startswith("author:"):
            raw_authors = line.split(":", 1)[1].strip()
            authors = [a.strip() for a in re.split(r"[;,]|\band\b", raw_authors) if a.strip()]
        elif lower.startswith("year:"):
            ym = _YEAR_RE.search(line)
            if ym:
                year = int(ym.group(1))
        elif lower.startswith("doi:"):
            doi = line.split(":", 1)[1].strip()
        elif lower.startswith("venue:") or lower.startswith("journal:"):
            venue = line.split(":", 1)[1].strip()

    if not title:
        first_line = next((ln.strip() for ln in cleaned.splitlines() if ln.strip()), path.stem)
        title = first_line[:180] if len(first_line) >= 8 else path.stem.replace("_", " ").replace("-", " ")

    if year is None:
        ym = _YEAR_RE.search(path.stem) or _YEAR_RE.search(cleaned[:600])
        if ym:
            year = int(ym.group(1))

    sections = split_academic_sections(cleaned)
    digest = hashlib.sha1(f"txt:{path.name}:{title.lower()}".encode("utf-8")).hexdigest()[:12]

    return [
        Paper(
            paper_id=f"local-txt-{digest}",
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            source="local",
            abstract=sections.get("abstract", ""),
            full_text=cleaned,
            sections=sections,
            local_path=str(path),
            has_full_text=True,
        )
    ]


def _parse_bibtex(path: Path) -> list[Paper]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    papers: list[Paper] = []
    for match in _BIB_ENTRY_RE.finditer(raw):
        cite_key = match.group(1).strip()
        body = match.group(2)
        fields: dict[str, str] = {}
        for fm in _BIB_FIELD_RE.finditer(body):
            key = fm.group(1).strip().lower()
            val = fm.group(2) or fm.group(3) or fm.group(4) or ""
            fields[key] = re.sub(r"\s+", " ", val.replace("{", "").replace("}", "")).strip()

        title = fields.get("title", cite_key)
        raw_authors = fields.get("author", "")
        authors = [a.strip() for a in raw_authors.split(" and ") if a.strip()]
        year = int(fields["year"]) if fields.get("year", "").isdigit() else None
        abstract = clean_extracted_text(fields.get("abstract", ""))
        sections = {"abstract": abstract} if abstract else {}

        digest = hashlib.sha1(f"bib:{cite_key}:{title.lower()}".encode("utf-8")).hexdigest()[:12]
        papers.append(
            Paper(
                paper_id=f"local-bib-{digest}",
                title=title,
                authors=authors,
                year=year,
                venue=fields.get("journal") or fields.get("booktitle") or "BibTeX",
                doi=fields.get("doi"),
                url=fields.get("url"),
                source="local",
                abstract=abstract,
                full_text="",
                sections=sections,
                local_path=str(path),
                has_full_text=False,
            )
        )
    return papers


def _parse_json(path: Path) -> list[Paper]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("papers", [data])
    papers: list[Paper] = []
    for idx, item in enumerate(items):
        if not isinstance(item, dict) or not item.get("title"):
            continue
        paper = Paper.from_dict(
            {
                "paper_id": item.get("paper_id") or f"local-json-{path.stem}-{idx}",
                **item,
            }
        )
        if paper.full_text and not paper.sections:
            paper.sections = split_academic_sections(paper.full_text, abstract=paper.abstract)
            paper.has_full_text = True
        elif paper.abstract and "abstract" not in paper.sections:
            paper.sections["abstract"] = clean_extracted_text(paper.abstract)
        paper.local_path = str(path)
        papers.append(paper)
    return papers


def parse_local_file(path: Path) -> list[Paper]:
    """Parse any supported local paper file into one or more Paper records."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return [parse_pdf_paper(path)]
    if suffix in (".txt", ".md"):
        return _parse_markdown_or_text(path)
    if suffix == ".bib":
        return _parse_bibtex(path)
    if suffix == ".json":
        return _parse_json(path)
    return []
