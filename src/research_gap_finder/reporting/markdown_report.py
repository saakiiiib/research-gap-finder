"""Evidence-grounded, research-gap-only Markdown report renderers (v0.3.0)."""

from __future__ import annotations

from ..models import CoverageMatrix, CrossTopicReport, GapItem, GapReport, NoveltyAuditReport, NoveltyMatch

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


def _format_match_bullet(m: NoveltyMatch, extra_note: str = "") -> str:
    authors_str = ", ".join(m.authors[:3]) + (" et al." if len(m.authors) > 3 else "") if m.authors else m.citation
    year_str = str(m.year) if m.year else "n.d."
    doi_str = f" | DOI: `{m.doi}`" if m.doi else ""
    link_str = f" | [Source]({m.url})" if m.url else ""
    venue_str = f" — *{m.venue}*" if m.venue else ""
    basis_badge = f"`{m.evidence_basis}`"
    lines = [
        f"- **{m.title}** ({authors_str}, {year_str}{venue_str}){doi_str}{link_str} [{basis_badge}]{extra_note}"
    ]
    if m.what_they_did:
        lines.append(f"  - *What this paper did:* {m.what_they_did}")
    return "\n".join(lines)


def _render_gap_block(gap: GapItem) -> list[str]:
    lines: list[str] = []
    years_str = (
        f"{gap.years_spanned[0]}-{gap.years_spanned[-1]}"
        if len(gap.years_spanned) >= 2
        else (str(gap.years_spanned[0]) if gap.years_spanned else "n/a")
    )
    lines.append(f"### `{gap.gap_id}` {gap.title}")
    lines.append(
        f"- **Status:** `{gap.status}` | "
        f"**Evidence Confidence:** `{gap.confidence}` | "
        f"**Evidence Basis:** `{gap.evidence_basis}` | "
        f"**Facet:** {gap.facet} | "
        f"**Papers:** {gap.paper_count} | "
        f"**Years:** {years_str}"
    )
    lines.append(f"- **Observed Signal (Fact):** {gap.summary}")

    if gap.evidence:
        lines.append("- **Supporting Papers & Quotes:**")
        for ev in gap.evidence:
            cite_link = f"[{ev.citation}]({ev.url})" if ev.url else ev.citation
            doi_tag = f" | DOI: `{ev.doi}`" if ev.doi else ""
            lines.append(
                f"  - **{cite_link}** (*{ev.section}* | `{ev.evidence_basis}`{doi_tag} — *{ev.paper_title}*): \"{ev.quote}\""
            )

    later_res = gap.metadata.get("potential_later_resolutions") or []
    if later_res:
        lines.append("- **Potential Later Resolutions Found in Corpus (Superseding Check):**")
        for res in later_res:
            link = f"[{res['citation']}]({res['url']})" if res.get("url") else str(res.get("citation", "Unknown"))
            doi_tag = f" | DOI: `{res['doi']}`" if res.get("doi") else ""
            lines.append(
                f"  - **{link}** (`{res.get('evidence_basis', 'abstract_only')}`{doi_tag} — *{res.get('title', '')}*): \"{res.get('quote', '')}\""
            )

    if gap.evidence_limitations:
        lines.append("- **Evidence Limitations & Caveats (Interpretation):**")
        for lim in gap.evidence_limitations:
            lines.append(f"  - {lim}")

    if gap.suggested_questions:
        lines.append("- **Candidate Research Question(s):**")
        for rq in gap.suggested_questions:
            lines.append(f"  - {rq}")

    if gap.verification_steps:
        lines.append("- **Required Verification Steps:**")
        for step in gap.verification_steps:
            lines.append(f"  - [ ] {step}")

    lines.append("")
    return lines


def _render_matrix_table(matrix: CoverageMatrix) -> list[str]:
    if not matrix.methods or not matrix.contexts:
        return ["*Not enough overlapping method/context signals detected yet. Add `custom_methods` and `custom_contexts` in `topic.json` or activate an optional `--profile`.*", ""]

    lines: list[str] = []
    header = "| Method \\ Context (Core-Usage Support) | " + " | ".join(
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
            if val == 0 and ((m_sup >= 2 and c_sup >= 2) or m_sup == 0 or c_sup == 0):
                row_cells.append("**0 (unobserved)**")
            else:
                row_cells.append(str(val))
        lines.append(f"| {_esc_pipe(m)} ({m_sup}) | " + " | ".join(row_cells) + " |")

    if matrix.mention_only_methods or matrix.mention_only_contexts:
        lines.append("")
        m_notes = [f"{k} ({v})" for k, v in matrix.mention_only_methods.items()]
        c_notes = [f"{k} ({v})" for k, v in matrix.mention_only_contexts.items()]
        lines.append(
            "> *Background-mention-only papers excluded from core-usage counts:* "
            + (f"Methods: {', '.join(m_notes)}" if m_notes else "Methods: none")
            + " | "
            + (f"Contexts: {', '.join(c_notes)}" if c_notes else "Contexts: none")
        )

    lines.append("")
    return lines


def render_gap_report_markdown(report: GapReport) -> str:
    """Render an evidence-grounded research-gap-only Markdown report."""
    s = report.stats
    year_span = f"{s.year_min}-{s.year_max}" if (s.year_min and s.year_max) else "n/a"
    sources_str = ", ".join(f"{k}: {v}" for k, v in sorted(s.sources_breakdown.items())) or "none"
    doc_types_str = ", ".join(f"{k}: {v}" for k, v in sorted(s.doc_types_breakdown.items())) or "unspecified"
    venues_str = (
        ", ".join(f"{_esc_pipe(k)} ({v})" for k, v in list(s.top_venues.items())[:6])
        if s.top_venues
        else "n/a"
    )
    profile_str = f"`{report.profile_used}`" if report.profile_used else "none (general academic core)"

    lines: list[str] = [
        f"# Research Gap Report: {report.topic_name}",
        "",
        f"> **Scope:** Strictly evidence-grounded research-gap analysis. Generated `{report.generated_at}` using zero-API-key analysis.",
        "> **Caution:** Zero hits in a sampled corpus represent `Unverified` leads, not proof of global novelty.",
        "",
        "## Corpus & Search Provenance (Confirmed Facts)",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Topic Slug | `{report.topic_slug}` |",
        f"| Optional Research Profile | {profile_str} |",
        f"| Total Papers Analyzed | **{s.total_papers}** ({s.full_text_papers} full-text, {s.abstract_only_papers} abstract-only) |",
        f"| Year Span | {year_span} |",
        f"| Sources | {sources_str} |",
        f"| Document Types | {doc_types_str} |",
        f"| Top Journals / Venues | {venues_str} |",
        f"| Explicit Limitations / Future Work Sections Parsed | {s.papers_with_limitations_section} limitations / {s.papers_with_future_work_section} future-work |",
        f"| Candidate Gaps Surfaced | **{len(report.gaps)}** |",
        "",
    ]

    if report.search_provenance:
        lines.extend(["### Recent Logged Searches", ""])
        lines.append("| Date (UTC) | Query | Succeeded Sources | Failed Sources | Raw -> Deduped |")
        lines.append("| --- | --- | --- | --- | ---: |")
        for rec in report.search_provenance[-8:]:
            ok_s = ", ".join(rec.get("sources_succeeded") or []) or "none"
            fail_dict = rec.get("sources_failed") or {}
            fail_s = ", ".join(fail_dict.keys()) if fail_dict else "none"
            lines.append(
                f"| `{rec.get('searched_at', 'n/a')}` | `{_esc_pipe(str(rec.get('query', '')))}` | "
                f"{ok_s} | {fail_s} | {rec.get('raw_count', 0)} -> {rec.get('deduplicated_count', 0)} |"
            )
        lines.append("")

    if s.full_text_papers == 0 and s.total_papers > 0:
        lines.extend(
            [
                "> **Evidence-Basis Warning:** All papers in this scan are abstract/metadata-only. "
                "Drop full PDFs into `papers/` or re-run `rgf fetch` with `--download-pdfs 5` before treating any gap as confirmed.",
                "",
            ]
        )

    lines.extend(["## Candidate Gap Summary Table", ""])
    if not report.gaps:
        lines.append("*No research gaps detected yet. Add papers to `papers/` or fetch a broader query.*")
        lines.append("")
    else:
        lines.append("| Rank | Gap ID | Status | Evidence Basis | Confidence | Papers | Gap Statement |")
        lines.append("| ---: | --- | --- | --- | --- | ---: | --- |")
        for idx, g in enumerate(report.gaps[:15], start=1):
            lines.append(
                f"| {idx} | `{g.gap_id}` | **{g.status}** | `{g.evidence_basis}` | {g.confidence} | {g.paper_count} | {_esc_pipe(g.title)} |"
            )
        lines.append("")

    section_order = [
        ("explicit_limitation", "1. Recurring Explicit Limitations"),
        ("future_work", "2. Deferred Future Work"),
        ("open_problem", "3. Field-Wide Open Problems"),
        ("coverage_blind_spot", "4. Method x Context Coverage Matrix & Unobserved Intersections"),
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
            lines.append("| Rigor Signal | Present / Checked | Coverage | Evidence Scope |")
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
        lines.extend(["## Unidirectional Method Transfer Leads (Require External Verification)", ""])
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

    lines.extend(["## Candidate Cross-Topic Research Gaps", ""])
    if not report.gaps:
        lines.append("*No strong cross-topic bridge gaps surfaced yet. Ensure each topic has sufficient analyzed papers.*")
        lines.append("")
    else:
        lines.append("| Rank | Gap ID | Status | Type | Confidence | Bridge Gap |")
        lines.append("| ---: | --- | --- | --- | --- | --- |")
        for idx, g in enumerate(report.gaps[:20], start=1):
            subtype = g.metadata.get("subtype", g.facet)
            lines.append(
                f"| {idx} | `{g.gap_id}` | **{g.status}** | `{subtype}` | {g.confidence} | {_esc_pipe(g.title)} |"
            )
        lines.append("")

        for gap in report.gaps:
            lines.extend(_render_gap_block(gap))

    return "\n".join(lines).rstrip() + "\n"


def render_novelty_audit_markdown(report: NoveltyAuditReport) -> str:
    """Render an evidence-grounded multi-dimensional literature overlap & gap-status audit."""
    sources_str = ", ".join(report.sources_used) if report.sources_used else "local_cache"
    topics_str = ", ".join(f"`{t}`" for t in report.topics_included) if report.topics_included else "none"
    profile_str = f"`{report.profile_used}`" if report.profile_used else "none (general core)"
    filt = report.filters_applied or {}
    filt_parts = []
    if filt.get("year_from") or filt.get("year_to"):
        filt_parts.append(f"years={filt.get('year_from') or '*'}..{filt.get('year_to') or '*'}")
    if filt.get("doc_types"):
        filt_parts.append(f"doc_types={','.join(filt['doc_types'])}")
    filt_str = ", ".join(filt_parts) if filt_parts else "none"

    lines: list[str] = [
        "# Evidence-Grounded Literature Overlap & Gap-Status Audit",
        "",
        f"> **Search Date (UTC):** `{report.generated_at}` | **Profile:** {profile_str} | **Sources:** `{sources_str}` | **Filters:** `{filt_str}` | **Cached Topics:** {topics_str}",
        "> **Methodological Note:** This tool does NOT assign arbitrary numeric novelty scores (e.g., 97/100) and never claims a topic is \"100% novel\" or \"guaranteed Q1\". Each candidate is classified strictly as `Already addressed`, `Partially addressed`, `Potentially open`, or `Unverified` with Novelty, Importance, Feasibility, and Evidence Confidence evaluated separately.",
        "",
        "## Summary Matrix",
        "",
        "| ID | Status | Evidence Confidence | Direct Overlaps (Used) | Mention-Only Hits | Partial Overlaps (N-1/N) | Checked (Full / Abs) | Candidate Topic |",
        "| --- | --- | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for c in report.candidates:
        lines.append(
            f"| `{c.candidate_id}` | **{c.status}** | `{c.evidence_confidence}` | "
            f"**{c.exact_collision_count}** | {c.mention_only_collision_count} | {c.near_neighbor_count} | "
            f"{c.total_papers_checked} ({c.full_text_checked} / {c.abstract_only_checked}) | {_esc_pipe(c.title)} |"
        )
    lines.append("")

    for c in report.candidates:
        lines.append(f"## `{c.candidate_id}` {c.title}")
        lines.append("")
        lines.append(f"- **Research Question:** {c.research_question}")
        lines.append(f"- **Gap Classification:** **`{c.status}`**")
        lines.append(f"- **1. Novelty (Overlap Signal):** {c.novelty_assessment}")
        lines.append(f"- **2. Importance:** {c.importance_assessment}")
        lines.append(f"- **3. Feasibility:** {c.feasibility_assessment}")
        lines.append(f"- **4. Evidence Confidence:** `{c.evidence_confidence}` — {c.evidence_confidence_reason}")
        lines.append(f"- **How Proposed Work Differs:** {c.how_proposed_differs}")
        lines.append("")

        lines.append("### Confirmed Facts (Search Scope & Counts)")
        for fact in c.confirmed_facts:
            lines.append(f"- {fact}")
        if c.queries_executed:
            lines.append(f"- **Queries Executed:** " + "; ".join(f"`{q}`" for q in c.queries_executed))
        lines.append(
            f"- **Sources Succeeded:** {', '.join(c.sources_succeeded) or 'none'}"
            + (
                f" | **Sources Failed:** {', '.join(f'{k} ({v})' for k, v in c.sources_failed.items())}"
                if c.sources_failed
                else " | **Sources Failed:** none"
            )
        )
        if c.neighbor_venues:
            v_str = ", ".join(f"{_esc_pipe(k)} ({v})" for k, v in list(c.neighbor_venues.items())[:6])
            lines.append(f"- **Venues of Closest Overlapping Papers:** {v_str}")
        lines.append("")

        lines.append("### Interpretations, Unanswered Questions & Evidence Limitations")
        for item in c.interpretations_and_limits:
            lines.append(f"- {item}")
        for uq in c.unanswered_questions:
            lines.append(f"- *What remains to verify:* {uq}")
        lines.append("")

        if c.direct_overlaps:
            lines.append(f"### Closest Direct Overlaps ({c.exact_collision_count} paper(s) actively using all {len(c.groups)} concept axes)")
            for m in c.direct_overlaps[:8]:
                lines.append(_format_match_bullet(m))
            lines.append("")
        else:
            lines.append(f"### Closest Direct Overlaps: **0** active-usage N/N matches found in {c.total_papers_checked} checked records")
            lines.append("")

        if c.mention_only_matches:
            lines.append(f"### Background-Mention-Only Hits ({c.mention_only_collision_count} paper(s) — NOT counted as direct usage collisions)")
            for m in c.mention_only_matches[:6]:
                mo_str = ", ".join(f"`{g}`" for g in m.mention_only_groups)
                lines.append(_format_match_bullet(m, extra_note=f" *(Mentioned in background only: {mo_str})*"))
            lines.append("")

        if c.partial_overlaps:
            lines.append(f"### Closest Partial Overlaps ({c.near_neighbor_count} paper(s) matching {len(c.groups) - 1}/{len(c.groups)} axes)")
            for m in c.partial_overlaps[:8]:
                miss_str = ", ".join(f"`{mg}`" for mg in m.missing_groups)
                lines.append(_format_match_bullet(m, extra_note=f" *(Missing axis: {miss_str})*"))
            lines.append("")

    if report.warnings:
        lines.extend(["## Search Warnings & Unavailable Sources", ""])
        for w in report.warnings[:20]:
            lines.append(f"- `{w}`")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
