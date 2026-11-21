"""Zero-fluff, research-gap-only Markdown report renderers."""

from __future__ import annotations

from ..models import CoverageMatrix, CrossTopicReport, GapItem, GapReport

_CATEGORY_LABELS: dict[str, str] = {
    "explicit_limitation": "Explicit Limitations",
    "future_work": "Deferred Future Work",
    "open_problem": "Field-Wide Open Problems",
    "coverage_blind_spot": "Coverage Matrix Blind Spots",
    "contradiction": "Cross-Paper Contradictions",
    "evaluation_gap": "Evaluation & Reproducibility Gaps",
    "temporal_gap": "Temporal & Frontier Gaps",
    "cross_topic_gap": "Cross-Topic Bridge Gaps",
}


def _esc_pipe(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _render_gap_block(gap: GapItem) -> list[str]:
    lines: list[str] = []
    years_str = (
        f"{gap.years_spanned[0]}-{gap.years_spanned[-1]}"
        if len(gap.years_spanned) >= 2
        else (str(gap.years_spanned[0]) if gap.years_spanned else "n/a")
    )
    lines.append(f"### `{gap.gap_id}` {gap.title}")
    lines.append(
        f"- **Severity:** `{gap.severity_score:.1f}/100` | "
        f"**Confidence:** `{gap.confidence}` | "
        f"**Facet:** {gap.facet} | "
        f"**Papers:** {gap.paper_count} | "
        f"**Years:** {years_str}"
    )
    lines.append(f"- **Gap Signal:** {gap.summary}")

    if gap.evidence:
        lines.append("- **Evidence Quotes:**")
        for ev in gap.evidence:
            cite_link = f"[{ev.citation}]({ev.url})" if ev.url else ev.citation
            lines.append(f"  - **{cite_link}** (*{ev.section}* — *{ev.paper_title}*): \"{ev.quote}\"")

    if gap.suggested_questions:
        lines.append("- **Candidate Research Question(s):**")
        for rq in gap.suggested_questions:
            lines.append(f"  - {rq}")

    if gap.verification_steps:
        lines.append("- **Verification Check:**")
        for step in gap.verification_steps:
            lines.append(f"  - [ ] {step}")

    lines.append("")
    return lines


def _render_matrix_table(matrix: CoverageMatrix) -> list[str]:
    if not matrix.methods or not matrix.contexts:
        return ["*Not enough overlapping method/context signals detected yet. Add `custom_methods` and `custom_contexts` in `topic.json` or ingest more papers.*", ""]

    lines: list[str] = []
    header = "| Method \\ Context (Support) | " + " | ".join(
        f"{_esc_pipe(c)} ({matrix.context_support.get(c, 0)})" for c in matrix.contexts
    ) + " |"
    sep = "| --- | " + " | ".join(["---:"] * len(matrix.contexts)) + " |"
    lines.append(header)
    lines.append(sep)

    for m in matrix.methods:
        m_sup = matrix.method_support.get(m, 0)
        row_cells: list[str] = []
        for c in matrix.contexts:
            val = matrix.counts.get(m, {}).get(c, 0)
            c_sup = matrix.context_support.get(c, 0)
            # Highlight high-support zero cells visually as blind spots
            if val == 0 and m_sup >= 2 and c_sup >= 2:
                row_cells.append("**0 (GAP)**")
            else:
                row_cells.append(str(val))
        lines.append(f"| {_esc_pipe(m)} ({m_sup}) | " + " | ".join(row_cells) + " |")

    lines.append("")
    return lines


def render_gap_report_markdown(report: GapReport) -> str:
    """Render a strict research-gap-only Markdown report."""
    s = report.stats
    year_span = f"{s.year_min}-{s.year_max}" if (s.year_min and s.year_max) else "n/a"
    sources_str = ", ".join(f"{k}: {v}" for k, v in sorted(s.sources_breakdown.items())) or "none"

    lines: list[str] = [
        f"# Research Gap Report: {report.topic_name}",
        "",
        f"> **Scope:** Strictly research gaps only (no generic summaries). Generated `{report.generated_at}` using zero-API-key analysis.",
        "",
        "## Corpus Provenance",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Topic Slug | `{report.topic_slug}` |",
        f"| Total Papers Analyzed | **{s.total_papers}** ({s.full_text_papers} full-text, {s.abstract_only_papers} abstract-only) |",
        f"| Year Span | {year_span} |",
        f"| Sources | {sources_str} |",
        f"| Explicit Limitations / Future Work Sections Parsed | {s.papers_with_limitations_section} limitations / {s.papers_with_future_work_section} future-work |",
        f"| Total Research Gaps Surfaced | **{len(report.gaps)}** |",
        "",
    ]

    if s.full_text_papers == 0 and s.total_papers > 0:
        lines.extend(
            [
                "> **Tip for deeper gap mining:** All papers in this scan are currently abstract-only. "
                "Drop PDFs into `papers/` or re-run `rgf fetch` with `--download-pdfs 5` to mine full `Limitations`, `Threats to Validity`, and `Future Work` sections.",
                "",
            ]
        )

    # Top Ranked Gap Leaderboard
    lines.extend(["## Priority Research Gap Leaderboard", ""])
    if not report.gaps:
        lines.append("*No research gaps detected yet. Add papers to `papers/` or fetch a broader query.*")
        lines.append("")
    else:
        lines.append("| Rank | Gap ID | Category | Severity | Confidence | Papers | Gap Statement |")
        lines.append("| ---: | --- | --- | ---: | --- | ---: | --- |")
        for idx, g in enumerate(report.gaps[:15], start=1):
            cat_label = _CATEGORY_LABELS.get(g.category, g.category)
            lines.append(
                f"| {idx} | `{g.gap_id}` | {cat_label} | {g.severity_score:.1f} | {g.confidence} | {g.paper_count} | {_esc_pipe(g.title)} |"
            )
        lines.append("")

    # Section-by-section detailed gap breakdowns
    section_order = [
        ("explicit_limitation", "1. Recurring Explicit Limitations"),
        ("future_work", "2. Deferred Future Work"),
        ("open_problem", "3. Field-Wide Open Problems"),
        ("coverage_blind_spot", "4. Method x Context Coverage Matrix & Blind Spots"),
        ("contradiction", "5. Cross-Paper Contradictions & Disputed Findings"),
        ("evaluation_gap", "6. Evaluation, Benchmark & Reproducibility Gaps"),
        ("temporal_gap", "7. Temporal, Stagnation & Emerging Frontier Gaps"),
    ]

    for cat_key, heading in section_order:
        cat_gaps = [g for g in report.gaps if g.category == cat_key]
        lines.append(f"## {heading}")
        lines.append("")

        if cat_key == "coverage_blind_spot":
            lines.extend(_render_matrix_table(report.coverage_matrix))

        if cat_key == "evaluation_gap" and report.evaluation_audit.get("rates"):
            lines.append("| Rigor Signal | Present / Checked | Coverage | Scope |")
            lines.append("| --- | ---: | ---: | --- |")
            for info in report.evaluation_audit["rates"].values():
                lines.append(
                    f"| {info['label']} | {info['present']}/{info['total_checked']} | {info['percent']:.1f}% | `{info['scope']}` |"
                )
            lines.append("")

        if not cat_gaps:
            lines.append("*No high-signal gaps flagged in this category for the current corpus.*")
            lines.append("")
            continue

        for gap in cat_gaps:
            lines.extend(_render_gap_block(gap))

    return "\n".join(lines).rstrip() + "\n"


def render_cross_topic_markdown(report: CrossTopicReport) -> str:
    """Render a cross-topic bridge gap comparison report in Markdown."""
    topics_header = " vs. ".join(report.topic_names)
    lines: list[str] = [
        f"# Cross-Topic Research Gap Report: {topics_header}",
        "",
        f"> Generated `{report.generated_at}` — strictly focused on cross-topic method transfers, shared bottlenecks, and evaluation asymmetries.",
        "",
        "## Compared Topics",
        "",
        "| Topic Slug | Topic Name | Papers Analyzed |",
        "| --- | --- | ---: |",
    ]
    for slug, name in zip(report.topic_slugs, report.topic_names):
        lines.append(f"| `{slug}` | {name} | {report.paper_counts.get(slug, 0)} |")
    lines.append("")

    if report.method_transfer_summary:
        lines.extend(["## Unidirectional Method Transfer Opportunities", ""])
        for direction, methods in report.method_transfer_summary.items():
            method_list = ", ".join(methods) if methods else "*none detected*"
            lines.append(f"- **`{direction}`**: {method_list}")
        lines.append("")

    if report.shared_themes:
        lines.extend(
            [
                "## Shared Unsolved Facets",
                "",
                ", ".join(f"`{t}`" for t in report.shared_themes),
                "",
            ]
        )

    lines.extend(["## Ranked Cross-Topic Research Gaps", ""])
    if not report.gaps:
        lines.append("*No strong cross-topic bridge gaps surfaced yet. Ensure each topic has sufficient analyzed papers.*")
        lines.append("")
    else:
        lines.append("| Rank | Gap ID | Type | Severity | Confidence | Bridge Gap |")
        lines.append("| ---: | --- | --- | ---: | --- | --- |")
        for idx, g in enumerate(report.gaps[:20], start=1):
            subtype = g.metadata.get("subtype", g.facet)
            lines.append(
                f"| {idx} | `{g.gap_id}` | `{subtype}` | {g.severity_score:.1f} | {g.confidence} | {_esc_pipe(g.title)} |"
            )
        lines.append("")

        for gap in report.gaps:
            lines.extend(_render_gap_block(gap))

    return "\n".join(lines).rstrip() + "\n"
