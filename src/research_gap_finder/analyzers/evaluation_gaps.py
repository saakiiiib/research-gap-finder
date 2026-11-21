"""Evaluation, benchmark monoculture, and reproducibility gap auditor.

Carefully scopes deep methodological audits (statistical tests, ablations, failure analysis)
to full-text papers when available, and flags lower confidence if only abstracts exist.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from ..models import CoverageMatrix, GapItem, Paper

_RIGOR_PATTERNS: dict[str, tuple[str, re.Pattern[str], bool]] = {
    # key -> (human label, regex, requires_full_text_for_high_confidence)
    "open_artifacts": (
        "Open Code / Data Availability",
        re.compile(
            r"(?:github\.com|gitlab\.com|huggingface\.co|osf\.io|zenodo\.org|"
            r"code\s+(?:is|will\s+be)\s+(?:publicly\s+)?available|"
            r"open-source\s+(?:code|implementation|dataset|benchmark)|"
            r"publicly\s+available\s+(?:code|dataset|data|repository))",
            re.IGNORECASE,
        ),
        False,
    ),
    "statistical_rigor": (
        "Statistical Significance & Uncertainty Reporting",
        re.compile(
            r"(?:p\s*[<≤=]\s*0?\.\d+|confidence\s+interval|95%\s*ci\b|"
            r"standard\s+deviation|error\s+bars?|t-test|wilcoxon|mann-whitney|"
            r"anova|bootstrap|statistically\s+significant)",
            re.IGNORECASE,
        ),
        True,
    ),
    "ablation_sensitivity": (
        "Ablation / Sensitivity Analysis",
        re.compile(
            r"\b(?:ablation\s+(?:study|studies|analysis|experiment)|"
            r"sensitivity\s+analysis|hyperparameter\s+sensitivity|robustness\s+check)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    "failure_analysis": (
        "Error / Failure-Mode Analysis",
        re.compile(
            r"\b(?:error\s+analysis|failure\s+(?:mode|case|analysis)|"
            r"qualitative\s+error|misclassification\s+analysis|when\s+(?:does\s+it|it)\s+fail)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    "external_validation": (
        "External / Out-of-Distribution / Human Validation",
        re.compile(
            r"\b(?:external\s+validation|out-of-distribution|human\s+evaluation|"
            r"expert\s+evaluation|prospective\s+validation|multi-center|real-world\s+deployment)\b",
            re.IGNORECASE,
        ),
        False,
    ),
    "cost_efficiency": (
        "Compute / Cost / Latency Analysis",
        re.compile(
            r"\b(?:computational\s+cost|inference\s+(?:time|latency|cost)|"
            r"wall-clock|runtime\s+comparison|memory\s+footprint|flops|energy\s+consumption|cost-effectiveness)\b",
            re.IGNORECASE,
        ),
        True,
    ),
}


def analyze_evaluation_gaps(
    papers: list[Paper],
    coverage_matrix: CoverageMatrix | None = None,
) -> tuple[dict[str, Any], list[GapItem]]:
    """Audit methodological rigor and benchmark diversity across the corpus."""
    if not papers:
        return {}, []

    full_text_papers = [p for p in papers if p.has_full_text]
    audit_scope_papers = full_text_papers if len(full_text_papers) >= 3 else papers
    using_full_text = len(full_text_papers) >= 3

    rates: dict[str, dict[str, Any]] = {}
    gaps: list[GapItem] = []

    for key, (label, pattern, full_text_sensitive) in _RIGOR_PATTERNS.items():
        subset = audit_scope_papers if full_text_sensitive else papers
        hits = 0
        for p in subset:
            non_ref = "\n".join(txt for sec, txt in p.sections.items() if sec != "references")
            blob = "\n".join([p.title, p.abstract, non_ref])
            if pattern.search(blob):
                hits += 1
        total = max(len(subset), 1)
        pct = round(100.0 * hits / total, 1)
        rates[key] = {
            "label": label,
            "present": hits,
            "total_checked": len(subset),
            "percent": pct,
            "scope": "full_text" if (full_text_sensitive and using_full_text) else "all_papers",
        }

        # Flag genuine deficits when corpus has enough papers to measure
        threshold = 20.0 if (full_text_sensitive and not using_full_text) else 30.0
        if len(subset) >= 4 and pct < threshold:
            scope_note = (
                f"full-text papers ({hits}/{len(subset)})"
                if (full_text_sensitive and using_full_text)
                else f"scanned papers ({hits}/{len(subset)}; abstract-only papers may omit body details)"
            )
            confidence = "high" if (using_full_text or not full_text_sensitive) and len(subset) >= 6 else (
                "medium" if (using_full_text or not full_text_sensitive) else "low"
            )
            severity = round(min(86.0, (100.0 - pct) * 0.65 + (14.0 if using_full_text or not full_text_sensitive else 0.0)), 1)

            gaps.append(
                GapItem(
                    gap_id="",
                    category="evaluation_gap",
                    title=f"Low {label.lower()} ({pct:.0f}% coverage)",
                    summary=(
                        f"Only {hits}/{len(subset)} ({pct:.1f}%) of {scope_note} show explicit signals of "
                        f"{label.lower()}."
                    ),
                    severity_score=severity,
                    confidence=confidence,
                    facet="Evaluation & Benchmarking",
                    paper_count=len(subset) - hits,
                    suggested_questions=[
                        f"How do reported state-of-the-art claims in this topic change when evaluated with rigorous {label.lower()}?"
                    ],
                    verification_steps=[
                        "Add full PDFs to `papers/` (or re-run with `--download-pdfs`) if this audit relied mainly on abstracts.",
                        f"Inspect the top 5 cited papers in the topic specifically for {label.lower()}.",
                    ],
                    metadata={"metric": key, "present": hits, "checked": len(subset), "percent": pct},
                )
            )

    # Check for benchmark / dataset monoculture using CoverageMatrix named datasets
    dataset_monoculture: dict[str, Any] = {}
    if coverage_matrix:
        ds_counts = Counter(
            {
                c.removeprefix("Dataset: "): cnt
                for c, cnt in coverage_matrix.context_support.items()
                if c.startswith("Dataset: ") and cnt > 0
            }
        )
        total_ds_mentions = sum(ds_counts.values())
        if len(ds_counts) >= 1 and total_ds_mentions >= 4:
            top_ds, top_cnt = ds_counts.most_common(1)[0]
            share = round(100.0 * top_cnt / total_ds_mentions, 1)
            dataset_monoculture = {
                "top_dataset": top_ds,
                "mentions": top_cnt,
                "total_dataset_mentions": total_ds_mentions,
                "share_percent": share,
                "distinct_datasets": len(ds_counts),
            }
            if share >= 55.0 and top_cnt >= 3:
                gaps.append(
                    GapItem(
                        gap_id="",
                        category="evaluation_gap",
                        title=f"Benchmark monoculture around '{top_ds}' ({share:.0f}% of dataset mentions)",
                        summary=(
                            f"'{top_ds}' accounts for {top_cnt}/{total_ds_mentions} ({share:.1f}%) of named dataset/benchmark "
                            f"references across this corpus ({len(ds_counts)} distinct datasets detected), risking overfitting to a single benchmark."
                        ),
                        severity_score=round(min(85.0, 48.0 + share * 0.4), 1),
                        confidence="medium",
                        facet="Evaluation & Benchmarking",
                        paper_count=top_cnt,
                        suggested_questions=[
                            f"Do top methods benchmarked on {top_ds} maintain their ranking on independent, out-of-distribution datasets?"
                        ],
                        verification_steps=[
                            f"Check whether {top_ds} has known label noise, data leakage, or saturation issues.",
                        ],
                        metadata=dataset_monoculture,
                    )
                )

    gaps.sort(key=lambda g: g.severity_score, reverse=True)
    audit_summary = {
        "total_papers": len(papers),
        "full_text_papers": len(full_text_papers),
        "rates": rates,
        "dataset_monoculture": dataset_monoculture,
    }
    return audit_summary, gaps
