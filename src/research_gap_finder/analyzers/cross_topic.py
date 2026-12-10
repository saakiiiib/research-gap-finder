"""Cross-topic bridge gap analyzer comparing two or more topics side-by-side.

Surfaces:
1. Unidirectional Method Transfer Gaps: methods mature in Topic A with 0 presence in Topic B.
2. Shared Unsolved Limitations: explicit limitations or open problems recurring in both topics.
3. Evaluation Rigor Asymmetries: validation practices strong in Topic A but weak in Topic B.
"""

from __future__ import annotations

from datetime import datetime, timezone
from itertools import combinations

from ..models import CrossTopicReport, EvidenceQuote, GapItem, GapReport
from .text_utils import build_tfidf_vectors, cosine_similarity


def compare_topic_reports(reports: list[GapReport]) -> CrossTopicReport:
    """Compare two or more single-topic GapReports to uncover cross-topic bridge gaps."""
    if len(reports) < 2:
        raise ValueError("At least two topic reports are required for cross-topic comparison.")

    gaps: list[GapItem] = []
    transfer_summary: dict[str, list[str]] = {}
    shared_themes: list[str] = []

    for rep_a, rep_b in combinations(reports, 2):
        # 1. Unidirectional Method Transfer Gaps (A -> B and B -> A)
        methods_a = rep_a.coverage_matrix.method_support
        methods_b = rep_b.coverage_matrix.method_support

        a_only = [
            (m, cnt) for m, cnt in methods_a.items()
            if cnt >= 2 and methods_b.get(m, 0) == 0
        ]
        b_only = [
            (m, cnt) for m, cnt in methods_b.items()
            if cnt >= 2 and methods_a.get(m, 0) == 0
        ]

        a_only.sort(key=lambda x: x[1], reverse=True)
        b_only.sort(key=lambda x: x[1], reverse=True)

        transfer_summary[f"{rep_a.topic_slug} -> {rep_b.topic_slug}"] = [m for m, _ in a_only[:6]]
        transfer_summary[f"{rep_b.topic_slug} -> {rep_a.topic_slug}"] = [m for m, _ in b_only[:6]]

        for method, count in a_only[:4]:
            score = min(90.0, 56.0 + count * 6.5)
            gaps.append(
                GapItem(
                    gap_id="",
                    category="cross_topic_gap",
                    title=f"Cross-topic transfer gap: '{method}' used in {rep_a.topic_name} ({count} papers) but absent in {rep_b.topic_name}",
                    summary=(
                        f"'{method}' appears in {count}/{rep_a.stats.total_papers} papers in '{rep_a.topic_name}' "
                        f"yet 0/{rep_b.stats.total_papers} papers in '{rep_b.topic_name}'."
                    ),
                    severity_score=round(score, 1),
                    confidence="high" if count >= 4 else "medium",
                    facet="Cross-Topic Method Transfer",
                    paper_count=count,
                    suggested_questions=[
                        f"Can '{method}', which is already established in {rep_a.topic_name}, solve open bottlenecks in {rep_b.topic_name}?"
                    ],
                    verification_steps=[
                        f"Search OpenAlex/arXiv for '\"{method}\" AND \"{rep_b.topic_name}\"' to confirm zero cross-pollination outside these samples.",
                    ],
                    metadata={
                        "subtype": "method_transfer",
                        "source_topic": rep_a.topic_slug,
                        "target_topic": rep_b.topic_slug,
                        "method": method,
                        "source_count": count,
                    },
                )
            )

        for method, count in b_only[:4]:
            score = min(90.0, 56.0 + count * 6.5)
            gaps.append(
                GapItem(
                    gap_id="",
                    category="cross_topic_gap",
                    title=f"Cross-topic transfer gap: '{method}' used in {rep_b.topic_name} ({count} papers) but absent in {rep_a.topic_name}",
                    summary=(
                        f"'{method}' appears in {count}/{rep_b.stats.total_papers} papers in '{rep_b.topic_name}' "
                        f"yet 0/{rep_a.stats.total_papers} papers in '{rep_a.topic_name}'."
                    ),
                    severity_score=round(score, 1),
                    confidence="high" if count >= 4 else "medium",
                    facet="Cross-Topic Method Transfer",
                    paper_count=count,
                    suggested_questions=[
                        f"Can '{method}', which is already established in {rep_b.topic_name}, address recurring gaps in {rep_a.topic_name}?"
                    ],
                    verification_steps=[
                        f"Search OpenAlex/arXiv for '\"{method}\" AND \"{rep_a.topic_name}\"' to confirm zero cross-pollination outside these samples.",
                    ],
                    metadata={
                        "subtype": "method_transfer",
                        "source_topic": rep_b.topic_slug,
                        "target_topic": rep_a.topic_slug,
                        "method": method,
                        "source_count": count,
                    },
                )
            )

        # 2. Shared Unsolved Limitations / Open Problems across both topics
        exp_a = [g for g in rep_a.gaps if g.category in ("explicit_limitation", "future_work", "open_problem")]
        exp_b = [g for g in rep_b.gaps if g.category in ("explicit_limitation", "future_work", "open_problem")]
        if exp_a and exp_b:
            texts = [f"{g.title} {g.summary}" for g in exp_a] + [f"{g.title} {g.summary}" for g in exp_b]
            vecs = build_tfidf_vectors(texts)
            vecs_a = vecs[: len(exp_a)]
            vecs_b = vecs[len(exp_a) :]

            def _ev_keys(g: GapItem) -> set[str]:
                return {
                    (e.paper_title or e.url or e.paper_id).strip().lower()
                    for e in g.evidence
                    if (e.paper_title or e.url or e.paper_id).strip()
                }

            shared_pairs: list[tuple[float, GapItem, GapItem]] = []
            for i, ga in enumerate(exp_a):
                keys_a = _ev_keys(ga)
                for j, gb in enumerate(exp_b):
                    keys_b = _ev_keys(gb)
                    # Require independent paper backing rather than matching an overlapping paper to itself
                    if keys_a and keys_b and keys_a == keys_b:
                        continue
                    sim = cosine_similarity(vecs_a[i], vecs_b[j])
                    facet_boost = 0.08 if (ga.facet == gb.facet and ga.facet != "Domain-Specific / Methodological") else 0.0
                    combined = sim + facet_boost
                    if combined >= 0.25:
                        shared_pairs.append((combined, ga, gb))

            shared_pairs.sort(key=lambda x: x[0], reverse=True)
            used_a: set[str] = set()
            used_b: set[str] = set()
            for sim, ga, gb in shared_pairs:
                if ga.gap_id in used_a or gb.gap_id in used_b:
                    continue
                used_a.add(ga.gap_id)
                used_b.add(gb.gap_id)
                theme_label = ga.facet if ga.facet == gb.facet else f"{ga.facet} / {gb.facet}"
                if theme_label not in shared_themes:
                    shared_themes.append(theme_label)

                ev: list[EvidenceQuote] = []
                if ga.evidence:
                    ev.append(ga.evidence[0])
                if gb.evidence:
                    ev.append(gb.evidence[0])

                score = min(94.0, 58.0 + sim * 45.0 + (ga.paper_count + gb.paper_count) * 2.0)
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="cross_topic_gap",
                        title=f"Shared unsolved bottleneck across {rep_a.topic_name} & {rep_b.topic_name} ({theme_label})",
                        summary=(
                            f"Both topics independently report unresolved gaps around {theme_label}: "
                            f"[{rep_a.topic_slug}] {ga.title} <-> [{rep_b.topic_slug}] {gb.title}."
                        ),
                        severity_score=round(score, 1),
                        confidence="high" if sim >= 0.35 else "medium",
                        facet=theme_label,
                        paper_count=ga.paper_count + gb.paper_count,
                        evidence=ev,
                        suggested_questions=[
                            f"Could a unified framework address the shared {theme_label} bottleneck spanning both {rep_a.topic_name} and {rep_b.topic_name}?"
                        ],
                        verification_steps=[
                            "Check whether partial solutions developed in one community are unknown to the other.",
                        ],
                        metadata={
                            "subtype": "shared_limitation",
                            "topic_a": rep_a.topic_slug,
                            "topic_b": rep_b.topic_slug,
                            "gap_a_id": ga.gap_id,
                            "gap_b_id": gb.gap_id,
                            "similarity": round(sim, 3),
                        },
                    )
                )
                if len(used_a) >= 4:
                    break

        # 3. Evaluation Rigor Asymmetry
        rates_a = (rep_a.evaluation_audit or {}).get("rates") or {}
        rates_b = (rep_b.evaluation_audit or {}).get("rates") or {}
        for metric_key, info_a in rates_a.items():
            info_b = rates_b.get(metric_key)
            if not info_b:
                continue
            diff = info_a["percent"] - info_b["percent"]
            if abs(diff) >= 35.0:
                stronger = rep_a if diff > 0 else rep_b
                weaker = rep_b if diff > 0 else rep_a
                high_pct = max(info_a["percent"], info_b["percent"])
                low_pct = min(info_a["percent"], info_b["percent"])
                label = info_a["label"]
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="cross_topic_gap",
                        title=f"Evaluation rigor gap: {weaker.topic_name} lags {stronger.topic_name} in {label}",
                        summary=(
                            f"{label} appears in {high_pct:.0f}% of scanned papers in '{stronger.topic_name}' "
                            f"versus only {low_pct:.0f}% in '{weaker.topic_name}'."
                        ),
                        severity_score=round(min(82.0, 48.0 + abs(diff) * 0.45), 1),
                        confidence="medium",
                        facet="Evaluation & Benchmarking",
                        paper_count=weaker.stats.total_papers,
                        suggested_questions=[
                            f"What changes when the {label.lower()} standards of {stronger.topic_name} are applied to {weaker.topic_name}?"
                        ],
                        verification_steps=[
                            "Confirm both topics have comparable full-text PDF coverage before drawing conclusions.",
                        ],
                        metadata={
                            "subtype": "evaluation_asymmetry",
                            "metric": metric_key,
                            "stronger_topic": stronger.topic_slug,
                            "weaker_topic": weaker.topic_slug,
                        },
                    )
                )

    gaps.sort(key=lambda g: g.severity_score, reverse=True)
    for idx, gap in enumerate(gaps, start=1):
        gap.gap_id = f"GAP-XTP-{idx:03d}"

    return CrossTopicReport(
        topic_slugs=[r.topic_slug for r in reports],
        topic_names=[r.topic_name for r in reports],
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        paper_counts={r.topic_slug: r.stats.total_papers for r in reports},
        gaps=gaps,
        method_transfer_summary=transfer_summary,
        shared_themes=shared_themes,
    )
