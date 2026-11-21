"""JSON serialization and deserialization for single-topic and cross-topic gap reports."""

from __future__ import annotations

import json
from pathlib import Path

from ..models import CorpusStats, CoverageMatrix, CrossTopicReport, EvidenceQuote, GapItem, GapReport


def save_gap_report_json(report: GapReport, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def save_cross_topic_json(report: CrossTopicReport, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def load_gap_report_json(path: Path) -> GapReport:
    data = json.loads(path.read_text(encoding="utf-8"))
    stats = CorpusStats(**data.get("stats", {}))
    cm_data = data.get("coverage_matrix", {})
    matrix = CoverageMatrix(
        methods=cm_data.get("methods", []),
        contexts=cm_data.get("contexts", []),
        counts=cm_data.get("counts", {}),
        method_support=cm_data.get("method_support", {}),
        context_support=cm_data.get("context_support", {}),
        method_papers=cm_data.get("method_papers", {}),
        context_papers=cm_data.get("context_papers", {}),
    )
    gaps: list[GapItem] = []
    for item in data.get("gaps", []):
        ev = [EvidenceQuote(**q) for q in item.get("evidence", [])]
        gaps.append(
            GapItem(
                gap_id=item["gap_id"],
                category=item["category"],
                title=item["title"],
                summary=item["summary"],
                severity_score=float(item["severity_score"]),
                confidence=item["confidence"],
                facet=item.get("facet", "general"),
                paper_count=int(item.get("paper_count", 1)),
                years_spanned=list(item.get("years_spanned", [])),
                evidence=ev,
                suggested_questions=list(item.get("suggested_questions", [])),
                verification_steps=list(item.get("verification_steps", [])),
                metadata=dict(item.get("metadata", {})),
            )
        )
    return GapReport(
        topic_slug=data["topic_slug"],
        topic_name=data["topic_name"],
        generated_at=data["generated_at"],
        stats=stats,
        gaps=gaps,
        coverage_matrix=matrix,
        evaluation_audit=data.get("evaluation_audit", {}),
        temporal_profile=data.get("temporal_profile", {}),
    )
