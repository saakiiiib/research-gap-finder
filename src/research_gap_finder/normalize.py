"""Scientific text normalization for consistent matching and deduplication.

Handles Unicode chemical subscripts/superscripts, typographic dashes, ligatures,
and common symbol normalization so equivalent scientific terms (e.g. `CH₃NH₃SnI₃`
vs `CH3NH3SnI3`, `Cs₂AgBiBr₆` vs `Cs2AgBiBr6`, `J–V` vs `J-V`) match reliably.
"""

from __future__ import annotations

import re
import unicodedata

_SUBSCRIPT_MAP = str.maketrans(
    {
        "₀": "0",
        "₁": "1",
        "₂": "2",
        "₃": "3",
        "₄": "4",
        "₅": "5",
        "₆": "6",
        "₇": "7",
        "₈": "8",
        "₉": "9",
        "₊": "+",
        "₋": "-",
        "ₓ": "x",
        "ₙ": "n",
        "ₘ": "m",
        "ᵢ": "i",
        "⁰": "0",
        "¹": "1",
        "²": "2",
        "³": "3",
        "⁴": "4",
        "⁵": "5",
        "⁶": "6",
        "⁷": "7",
        "⁸": "8",
        "⁹": "9",
        "⁺": "+",
        "⁻": "-",
        "\u00a0": " ",
        "\u2009": " ",
        "\u202f": " ",
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00ad": "",
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
    }
)

_GREEK_WORD_REPLACEMENTS: list[tuple[str, str]] = [
    ("Δ", "delta "),
    ("δ", "delta "),
    ("α", "alpha "),
    ("β", "beta "),
    ("γ", "gamma "),
    ("λ", "lambda "),
    ("μ", "micro "),
    ("η", "eta "),
    ("τ", "tau "),
]


def normalize_scientific_text(text: str, expand_greek: bool = False) -> str:
    """Normalize Unicode formulas, dashes, ligatures, and whitespace for matching."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFC", text).translate(_SUBSCRIPT_MAP)
    if expand_greek:
        for src, dst in _GREEK_WORD_REPLACEMENTS:
            if src in norm:
                norm = norm.replace(src, dst)
    return norm


def normalize_title_for_dedup(title: str) -> str:
    """Normalize paper titles (including chemical formulas and punctuation) for deduplication."""
    if not title:
        return ""
    norm = normalize_scientific_text(title, expand_greek=True).lower()
    # Strip accents/diacritics (e.g. Schrödinger -> schrodinger)
    norm = "".join(
        ch for ch in unicodedata.normalize("NFKD", norm) if not unicodedata.combining(ch)
    )
    # Remove leading articles that vary across indices ("A Study..." vs "Study...")
    norm = re.sub(r"^(?:the|a|an)\s+", "", norm.strip())
    return re.sub(r"[^a-z0-9]+", "", norm)
