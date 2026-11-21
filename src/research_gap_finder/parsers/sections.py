"""Academic text cleaning and section boundary detection.

Isolates high-signal sections (Limitations, Future Work, Threats to Validity,
Discussion, Conclusion, Abstract) and separates References/Bibliography so
cited paper titles never create false-positive gap detections.
"""

from __future__ import annotations

import re

# Ordered from most specific to most general so "Limitations and Future Work"
# maps cleanly to limitations/future_work instead of generic discussion.
_SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "references",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:references|bibliography|works\s+cited|literature\s+cited|"
            r"acknowledg(?:e)?ments?|funding|author\s+contributions?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "limitations",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:limitations?(?:\s+(?:and|&)\s+[\w\s]+)?|"
            r"threats?\s+to\s+validity|"
            r"caveats?(?:\s+and\s+limitations?)?|"
            r"study\s+limitations?|"
            r"broader\s+impact\s+and\s+limitations?|"
            r"ethical\s+considerations?\s+and\s+limitations?|"
            r"weaknesses?\s+and\s+limitations?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "future_work",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:future\s+(?:work|directions?|research|perspectives?|outlook)|"
            r"open\s+(?:problems?|questions?|challenges?)|"
            r"research\s+agenda|directions?\s+for\s+future\s+work)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "conclusion",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:conclusions?(?:\s+(?:and|&)\s+[\w\s]+)?|"
            r"concluding\s+remarks?|"
            r"summary\s+and\s+conclusions?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "discussion",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:discussion(?:\s+(?:and|&)\s+[\w\s]+)?|"
            r"general\s+discussion|"
            r"implications?(?:\s+and\s+limitations?)?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "results",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:results?(?:\s+(?:and|&)\s+(?:analysis|discussion))?|"
            r"empirical\s+results?|findings?|"
            r"experimental\s+results?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "experiments",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:experiments?|experimental\s+(?:setup|design|evaluation)|"
            r"evaluation|benchmarks?\s+and\s+datasets?|datasets?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "methodology",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:methods?|methodology|materials?\s+and\s+methods?|"
            r"approach|proposed\s+(?:method|framework|approach|model)|"
            r"system\s+design|study\s+design)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "related_work",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:related\s+work|literature\s+review|background|"
            r"prior\s+work|previous\s+work|state\s+of\s+the\s+art)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "introduction",
        re.compile(
            r"^(?:(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z])\.?\s+)?"
            r"(?:introduction|overview|motivation)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "abstract",
        re.compile(r"^(?:abstract|summary)\s*:?$", re.IGNORECASE),
    ),
]

_INLINE_ABSTRACT_RE = re.compile(r"^(?:abstract)\s*[:.\-\u2014]\s+(.+)$", re.IGNORECASE)
_PAGE_NUMBER_LINE_RE = re.compile(r"^\s*(?:page\s+\d+(?:\s+of\s+\d+)?|\d{1,4})\s*$", re.IGNORECASE)
_HYPHEN_BREAK_RE = re.compile(r"([A-Za-z]{2,})-\n([a-z]{2,})")


def clean_extracted_text(raw_text: str) -> str:
    """Normalize line endings, de-hyphenate wrapped words, and remove lone page numbers."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "\n\n")
    # Fix soft hyphens and ligatures commonly emitted by PDF extractors
    replacements = {
        "\u00ad": "",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb00": "ff",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": " - ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)

    # De-hyphenate words split across PDF line breaks
    text = _HYPHEN_BREAK_RE.sub(r"\1\2", text)

    raw_lines = [line.strip() for line in text.split("\n")]
    # Detect review/preprint PDFs with margin line numbers (e.g. "901 3.2 Limitations")
    margin_num_re = re.compile(r"^(\d{1,4})\s+(\S.*)$")
    margin_hits = sum(1 for ln in raw_lines if margin_num_re.match(ln))
    strip_margin_nums = margin_hits >= 15

    cleaned_lines: list[str] = []
    for stripped in raw_lines:
        if _PAGE_NUMBER_LINE_RE.match(stripped):
            continue
        if strip_margin_nums:
            m = margin_num_re.match(stripped)
            if m and not re.match(r"^\d{1,2}\.\s", stripped):
                # Do not strip actual years (1990-2039) starting a citation line
                num_val = int(m.group(1))
                if not (1950 <= num_val <= 2039):
                    stripped = m.group(2).strip()
        cleaned_lines.append(stripped)

    # Collapse runs of >2 blank lines
    collapsed = re.sub(r"\n{3,}", "\n\n", "\n".join(cleaned_lines))
    # Re-run hyphenation cleanup in case margin numbers interrupted hyphenated line wraps
    collapsed = _HYPHEN_BREAK_RE.sub(r"\1\2", collapsed)
    return collapsed.strip()


def _detect_heading(line: str) -> str | None:
    """Return canonical section name if `line` looks like an academic heading."""
    candidate = line.strip()
    if not candidate:
        return None
    # Strip markdown heading markers like "## 6. Limitations"
    candidate = re.sub(r"^#{1,6}\s*", "", candidate).strip()
    candidate = candidate.rstrip(":").strip()

    # Headings are short and rarely end with a period followed by more text
    if len(candidate) > 95 or len(candidate.split()) > 12:
        return None
    if candidate.endswith(".") and not re.match(r"^\d+\.", candidate):
        return None

    # Special case: "Limitations and Future Work" or "Conclusion and Future Work"
    lowered = candidate.lower()
    if "limitation" in lowered and "future" in lowered:
        return "limitations"

    for section_name, pattern in _SECTION_PATTERNS:
        if pattern.match(candidate):
            return section_name
    return None


def split_academic_sections(text: str, abstract: str = "") -> dict[str, str]:
    """Split a cleaned paper text into canonical academic sections.

    Returns a dictionary mapping section names (e.g. `abstract`, `limitations`,
    `future_work`, `discussion`, `conclusion`, `references`, `body`) to text.
    """
    cleaned = clean_extracted_text(text)
    sections: dict[str, list[str]] = {}
    current_section = "header"

    for line in cleaned.split("\n"):
        stripped = line.strip()
        if not stripped:
            if current_section in sections:
                sections[current_section].append("")
            continue

        inline_abs = _INLINE_ABSTRACT_RE.match(stripped)
        if inline_abs:
            current_section = "abstract"
            sections.setdefault("abstract", []).append(inline_abs.group(1).strip())
            continue

        detected = _detect_heading(stripped)
        if detected is not None:
            current_section = detected
            sections.setdefault(current_section, [])
            continue

        sections.setdefault(current_section, []).append(stripped)

    merged: dict[str, str] = {}
    for name, lines in sections.items():
        # Join wrapped lines within paragraphs while keeping blank-line paragraph breaks
        paragraphs: list[str] = []
        buf: list[str] = []
        for item in lines:
            if not item:
                if buf:
                    paragraphs.append(" ".join(buf))
                    buf = []
            else:
                buf.append(item)
        if buf:
            paragraphs.append(" ".join(buf))
        joined = "\n\n".join(p.strip() for p in paragraphs if p.strip()).strip()
        if joined:
            merged[name] = joined

    # Preserve explicitly supplied abstract if none detected in full text
    if abstract and abstract.strip() and "abstract" not in merged:
        merged["abstract"] = clean_extracted_text(abstract)

    # If no headings were detected at all, put header content under body
    non_header = [k for k in merged if k not in ("header", "abstract")]
    if not non_header and "header" in merged:
        merged["body"] = merged.pop("header")

    return merged
