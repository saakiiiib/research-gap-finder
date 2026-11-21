"""End-to-end research-gap analysis pipeline orchestrating all zero-API-key detectors."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from ..models import CorpusStats, GapItem, GapReport, Paper, TopicConfig
from .contradictions import analyze_contradictions
from .coverage_matrix import build_coverage_matrix
from .evaluation_gaps import analyze_evaluation_gaps
from .explicit_gaps import analyze_explicit_gaps
from .temporal_gaps import analyze_temporal_gaps

_CATEGORY_PREFIX: dict[str, str] = {
    "explicit_limitation": "LIM",
    "future_work": "FUT",
    "open_problem": "OPN",
    "coverage_blind_spot": "MAT",
    "contradiction": "CON",
    "evaluation_gap": "EVL",
    "temporal_gap": "TMP",
    "cross_topic_gap": "XTP",
}


def compute_corpus_stats(papers: list[Paper]) -> CorpusStats:
    """Summarize factual provenance stats of the analyzed paper set."""
    years = [p.year for p in papers if p.year is not None]
    sources = Counter(p.source for p in papers)
    full_text = sum(1 for p in papers if p.has_full_text)
    with_lim = sum(1 for p in papers if "limitations" in p.sections)
    with_fut = sum(1 for p in papers if "future_work" in p.sections)

    return CorpusStats(
        total_papers=len(papers),
        full_text_papers=full_text,
        abstract_only_papers=len(papers) - full_text,
        year_min=min(years) if years else None,
        year_max=max(years) if years else None,
        sources_breakdown=dict(sources),
        papers_with_limitations_section=with_lim,
        papers_with_future_work_section=with_fut,
    )


def _assign_gap_ids(gaps: list[GapItem]) -> list[GapItem]:
    counters: Counter[str] = Counter()
    for gap in gaps:
        prefix = _CATEGORY_PREFIX.get(gap.category, "GAP")
        counters[prefix] += 1
        gap.gap_id = f"GAP-{prefix}-{counters[prefix]:03d}"
    return gaps


def run_gap_pipeline(
    papers: list[Paper],
    topic_slug: str,
    topic_name: str,
    config: TopicConfig | None = None,
) -> GapReport:
    """Run all 6 single-topic gap analyzers and produce a ranked GapReport."""
    stats = compute_corpus_stats(papers)

    explicit_gaps = analyze_explicit_gaps(papers)
    matrix, coverage_gaps = build_coverage_matrix(papers, config=config)
    contradiction_gaps = analyze_contradictions(papers)
    eval_audit, eval_gaps = analyze_evaluation_gaps(papers, coverage_matrix=matrix)
    temporal_profile, temporal_gaps = analyze_temporal_gaps(papers)

    all_gaps: list[GapItem] = (
        explicit_gaps
        + coverage_gaps
        + contradiction_gaps
        + eval_gaps
        + temporal_gaps
    )

    # Sort globally by severity descending, then confidence tier, then paper backing
    conf_rank = {"high": 3, "medium": 2, "low": 1}
    all_gaps.sort(
        key=lambda g: (g.severity_score, conf_rank.get(g.confidence, 0), g.paper_count),
        reverse=True,
    )
    _assign_gap_ids(all_gaps)

    return GapReport(
        topic_slug=topic_slug,
        topic_name=topic_name,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        stats=stats,
        gaps=all_gaps,
        coverage_matrix=matrix,
        evaluation_audit=eval_audit,
        temporal_profile=temporal_profile,
    )
