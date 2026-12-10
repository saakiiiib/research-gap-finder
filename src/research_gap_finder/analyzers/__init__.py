"""Research-gap-only analyzers (explicit, coverage matrix, contradictions, evaluation, temporal, cross-topic)."""

from .contradictions import analyze_contradictions
from .coverage_matrix import build_coverage_matrix, parse_custom_taxonomy_entry
from .cross_topic import compare_topic_reports
from .evaluation_gaps import analyze_evaluation_gaps
from .explicit_gaps import analyze_explicit_gaps
from .novelty import audit_candidates_novelty, audit_single_candidate
from .pipeline import compute_corpus_stats, run_gap_pipeline
from .temporal_gaps import analyze_temporal_gaps

__all__ = [
    "analyze_contradictions",
    "analyze_evaluation_gaps",
    "analyze_explicit_gaps",
    "analyze_temporal_gaps",
    "audit_candidates_novelty",
    "audit_single_candidate",
    "build_coverage_matrix",
    "compare_topic_reports",
    "compute_corpus_stats",
    "parse_custom_taxonomy_entry",
    "run_gap_pipeline",
]
