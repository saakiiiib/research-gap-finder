"""Evaluation, benchmark monoculture, and reproducibility gap auditor.

Keeps core checks general across academic disciplines while allowing optional
ResearchProfile domain checks (e.g., physical limits or calibration standards).
Distinguishes full-text vs abstract-only audits explicitly.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from ..models import CoverageMatrix, GapItem, Paper
from ..normalize import normalize_scientific_text
from ..profiles import ResearchProfile

# General, discipline-agnostic rigor patterns (domain-specific checks belong in profiles)
_RIGOR_PATTERNS: dict[str, tuple[str, re.Pattern[str], bool]] = {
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
        "External / Out-of-Distribution / Empirical Validation",
        re.compile(
            r"\b(?:external\s+validation|out-of-distribution|human\s+evaluation|"
            r"expert\s+evaluation|prospective\s+validation|multi-center|real-world\s+deployment|"
            r"empirical\s+validation|experimental\s+(?:validation|calibration|verification))\b",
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
    "validation_leakage_control": (
        "Cross-Validation & Out-of-Sample Leakage Control",
        re.compile(
            r"\b(?:k-fold|five-fold|ten-fold|cross-validation|hold-?out\s+test|"
            r"out-of-sample|nested\s+cross-validation|leakage-free|group\s+(?:split|k-fold))\b",
            re.IGNORECASE,
        ),
        True,
    ),
}


def analyze_evaluation_gaps(
    papers: list[Paper],
    coverage_matrix: CoverageMatrix | None = None,
    profile: ResearchProfile | None = None,
) -> tuple[dict[str, Any], list[GapItem]]:
    """Audit methodological rigor and benchmark diversity across the corpus."""
    if not papers:
        return {}, []

    full_text_papers = [p for p in papers if p.has_full_text]
    audit_scope_papers = full_text_papers if len(full_text_papers) >= 3 else papers
    using_full_text = len(full_text_papers) >= 3

    patterns_to_run: dict[str, tuple[str, re.Pattern[str], bool]] = dict(_RIGOR_PATTERNS)
    if profile and profile.rigor_patterns:
        for key, spec in profile.rigor_patterns.items():
            raw_pat = spec.get("pattern")
            lbl = spec.get("label") or key
            req_ft = bool(spec.get("requires_full_text", True))
            if raw_pat:
                try:
                    patterns_to_run[key] = (str(lbl), re.compile(str(raw_pat), re.IGNORECASE), req_ft)
                except re.error:
                    continue

    rates: dict[str, dict[str, Any]] = {}
    gaps: list[GapItem] = []

    for key, (label, pattern, full_text_sensitive) in patterns_to_run.items():
        subset = audit_scope_papers if full_text_sensitive else papers
        hits = 0
        for p in subset:
            non_ref = "\n".join(txt for sec, txt in p.sections.items() if sec != "references")
            blob = normalize_scientific_text("\n".join([p.title, p.abstract, non_ref]))
            if pattern.search(blob):
                hits += 1
        total = max(len(subset), 1)
        pct = round(100.0 * hits / total, 1)
        scope_label = "full_text" if (full_text_sensitive and using_full_text) else (
            "mixed" if len(full_text_papers) > 0 else "abstract_only"
        )
        rates[key] = {
            "label": label,
            "present": hits,
            "total_checked": len(subset),
            "percent": pct,
            "scope": scope_label,
        }

        threshold = 20.0 if (full_text_sensitive and not using_full_text) else 30.0
        if len(subset) >= 4 and pct < threshold:
            scope_note = (
                f"full-text papers ({hits}/{len(subset)})"
                if (full_text_sensitive and using_full_text)
                else f"scanned papers ({hits}/{len(subset)}; abstract-only papers often omit methodological details)"
            )
            if (using_full_text or not full_text_sensitive) and len(subset) >= 6:
                confidence = "high" if using_full_text else "medium"
                status = "Potentially open"
            elif using_full_text:
                confidence = "medium"
                status = "Potentially open"
            else:
                confidence = "low"
                status = "Unverified"

            severity = round(
                min(86.0, (100.0 - pct) * 0.65 + (14.0 if using_full_text else 0.0)),
                1,
            )
            limits: list[str] = []
            if not using_full_text:
                limits.append(
                    f"Only {len(full_text_papers)}/{len(papers)} paper(s) have full text parsed; abstracts frequently omit details such as {label.lower()}."
                )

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
                    status=status,
                    evidence_basis=scope_label,
                    paper_count=len(subset) - hits,
                    evidence_limitations=limits,
                    suggested_questions=[
                        f"How do reported conclusions in this topic hold up when evaluated with rigorous {label.lower()}?"
                    ],
                    verification_steps=[
                        "Inspect full PDFs (or re-run with `--download-pdfs`) if this audit relied mostly on abstracts.",
                        f"Audit the top 5 cited papers in the topic specifically for {label.lower()}.",
                    ],
                    metadata={"metric": key, "present": hits, "checked": len(subset), "percent": pct},
                )
            )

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
                basis = "full_text" if using_full_text else ("mixed" if full_text_papers else "abstract_only")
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
                        confidence="medium" if using_full_text else "low",
                        facet="Evaluation & Benchmarking",
                        status="Potentially open" if using_full_text else "Unverified",
                        evidence_basis=basis,
                        paper_count=top_cnt,
                        evidence_limitations=[] if using_full_text else ["Based primarily on abstracts; check body sections for additional datasets."],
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
        "abstract_only_papers": len(papers) - len(full_text_papers),
        "rates": rates,
        "dataset_monoculture": dataset_monoculture,
    }
    return audit_summary, gaps
