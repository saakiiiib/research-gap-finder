"""Human-readable, Markdown, JSON, and local GitHub catalog reporting utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import ResolutionResult

PACKAGE_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CATALOG_PATH = PACKAGE_ROOT / "data" / "github_repos.json"


def load_github_catalog(path: Path | None = None) -> dict[str, Any]:
    """Load the curated local GitHub repository dataset."""
    target = path or DEFAULT_CATALOG_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def filter_github_catalog(
    catalog: dict[str, Any],
    *,
    category: str | None = None,
    language: str | None = None,
    query: str | None = None,
    include_archived: bool = True,
) -> list[dict[str, Any]]:
    """Filter curated GitHub repositories by category, language, or free-text query."""
    repos = catalog.get("repositories") or []
    out: list[dict[str, Any]] = []
    q_low = (query or "").strip().lower()
    cat_low = (category or "").strip().lower()
    lang_low = (language or "").strip().lower()

    for repo in repos:
        if not include_archived and repo.get("archived"):
            continue
        if cat_low and (repo.get("category") or "").lower() != cat_low:
            continue
        if lang_low and (repo.get("language") or "").lower() != lang_low:
            continue
        if q_low:
            haystack = " ".join(
                [
                    str(repo.get("full_name") or ""),
                    str(repo.get("description") or ""),
                    str(repo.get("access_mechanism") or ""),
                    str(repo.get("how_it_helps") or ""),
                    " ".join(repo.get("topics") or []),
                ]
            ).lower()
            if q_low not in haystack:
                continue
        out.append(repo)
    return out


def format_resolution_text(result: ResolutionResult, *, verbose: bool = False) -> str:
    """Format a `ResolutionResult` cleanly for terminal display."""
    q = result.query
    lines: list[str] = []
    lines.append("=" * 76)
    lines.append(f"Paper: {q.title or q.raw_input}")
    meta_parts: list[str] = []
    if q.doi:
        meta_parts.append(f"DOI={q.doi}")
    if q.arxiv_id:
        meta_parts.append(f"arXiv={q.arxiv_id}")
    if q.pmcid:
        meta_parts.append(f"PMCID={q.pmcid}")
    if q.year:
        meta_parts.append(f"Year={q.year}")
    if q.venue:
        meta_parts.append(f"Venue={q.venue}")
    if meta_parts:
        lines.append("Metadata: " + " | ".join(meta_parts))
    if q.authors:
        author_preview = ", ".join(q.authors[:4]) + (" et al." if len(q.authors) > 4 else "")
        lines.append(f"Authors:  {author_preview}")

    lines.append("-" * 76)
    if result.oa_found and result.best_candidate:
        best = result.best_candidate
        lines.append(
            f"STATUS: LEGAL OPEN ACCESS FOUND ({len(result.candidates)} unique link(s))"
        )
        lines.append(
            f"Best Route [{best.provider} | {best.url_type} | {best.oa_status} | {best.version} | score={best.score}]:"
        )
        lines.append(f"  {best.url}")
        if len(result.candidates) > 1:
            lines.append("\nAll Legal OA Candidates:")
            for idx, cand in enumerate(result.candidates[:10], 1):
                lines.append(
                    f"  {idx:2d}. [{cand.provider:16s} | {cand.url_type:12s} | {cand.version:16s} | {cand.score:2d}] {cand.url}"
                )
    else:
        lines.append("STATUS: NO FREE OPEN ACCESS COPY INDEXED")
        lines.append("Next legal steps: institutional library proxy / ILL, publisher TDM API, or author email request.")

    if result.downloaded_pdf_path:
        lines.append(f"\nDownloaded Legal OA PDF: {result.downloaded_pdf_path}")
    elif result.download_error:
        lines.append(f"\nDownload Note: {result.download_error}")

    if result.institutional_links:
        lines.append("\nAuthorized Institutional Access Links (Your Library Account):")
        for link in result.institutional_links:
            lines.append(f"  - [{link.repository_name}] {link.url}")

    if result.tdm_hints:
        lines.append("\nOfficial Publisher TDM Hints:")
        for hint in result.tdm_hints:
            lines.append(f"  - {hint}")

    if verbose or not result.oa_found:
        lines.append("\nProvider Audit Trail:")
        for out in result.provider_outcomes:
            lines.append(
                f"  - {out.provider:18s} {out.status:12s} ({out.elapsed_ms:4d} ms) {out.message}"
            )

    if result.author_request_draft:
        lines.append("\nPolite Author-Request Email Draft:")
        lines.append("-" * 76)
        lines.append(result.author_request_draft.rstrip())

    lines.append("=" * 76)
    return "\n".join(lines)


def format_resolution_markdown(result: ResolutionResult) -> str:
    """Render a `ResolutionResult` as a structured Markdown dossier."""
    q = result.query
    lines = [
        f"# Legal Paper Access Dossier: {q.title or q.raw_input}",
        "",
        f"- **Input:** `{q.raw_input}`",
        f"- **DOI:** `{q.doi or '—'}`",
        f"- **arXiv ID:** `{q.arxiv_id or '—'}`",
        f"- **PMCID:** `{q.pmcid or '—'}`",
        f"- **Year / Venue:** {q.year or '—'} / {q.venue or '—'}",
        f"- **Legal Open Access Found:** {'Yes' if result.oa_found else 'No'}",
        "",
    ]
    if result.candidates:
        lines.extend(
            [
                "## Ranked Legal Open Access Candidates",
                "",
                "| Score | Provider | Type | OA Status | Version | Repository | URL |",
                "| ---: | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for c in result.candidates:
            lines.append(
                f"| {c.score} | `{c.provider}` | `{c.url_type}` | `{c.oa_status}` | `{c.version}` | {c.repository_name or '—'} | {c.url} |"
            )
        lines.append("")

    if result.institutional_links:
        lines.append("## Authorized Institutional Library Links")
        lines.append("")
        for link in result.institutional_links:
            lines.append(f"- **{link.repository_name}**: {link.url} — {link.notes}")
        lines.append("")

    if result.tdm_hints:
        lines.append("## Official Publisher TDM Hints")
        lines.append("")
        for hint in result.tdm_hints:
            lines.append(f"- {hint}")
        lines.append("")

    lines.extend(
        [
            "## Provider Audit Trail",
            "",
            "| Provider | Status | Candidates | Latency (ms) | Notes |",
            "| --- | --- | ---: | ---: | --- |",
        ]
    )
    for out in result.provider_outcomes:
        safe_msg = out.message.replace("|", "\\|")
        lines.append(
            f"| `{out.provider}` | `{out.status}` | {out.candidates_found} | {out.elapsed_ms} | {safe_msg} |"
        )
    lines.append("")

    if result.author_request_draft:
        lines.extend(
            [
                "## Polite Author-Request Email Draft",
                "",
                "```text",
                result.author_request_draft.rstrip(),
                "```",
                "",
            ]
        )
    return "\n".join(lines)
