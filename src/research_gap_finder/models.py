"""Core data models for papers, evidence quotes, coverage matrices, and gap reports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

GAP_STATUS_VALUES = (
    "Already addressed",
    "Partially addressed",
    "Potentially open",
    "Unverified",
)


@dataclass
class Paper:
    """Normalized academic paper record from an API source or local file."""

    paper_id: str
    title: str
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str = ""
    doi: str | None = None
    arxiv_id: str | None = None
    url: str | None = None
    pdf_url: str | None = None
    source: str = "local"  # openalex | arxiv | crossref | europepmc | s2 | local
    doc_type: str = ""  # article | preprint | review | proceedings | book-chapter | other
    abstract: str = ""
    full_text: str = ""
    sections: dict[str, str] = field(default_factory=dict)
    concepts: list[str] = field(default_factory=list)
    citations: int | None = None
    local_path: str | None = None
    has_full_text: bool = False

    def short_citation(self) -> str:
        """Format a compact author-year citation string."""
        first_author = self.authors[0] if self.authors else "Unknown"
        parts = first_author.replace(",", " ").split()
        surname = parts[-1] if "," not in first_author and parts else (parts[0] if parts else "Unknown")
        if len(self.authors) > 1:
            author_str = f"{surname} et al."
        else:
            author_str = surname
        year_str = str(self.year) if self.year else "n.d."
        return f"{author_str}, {year_str}"

    def resolved_url(self) -> str | None:
        """Return a working source URL, preferring explicit landing URL or canonical DOI/arXiv link."""
        if self.url and self.url.strip():
            return self.url.strip()
        if self.doi and self.doi.strip():
            return f"https://doi.org/{self.doi.strip()}"
        if self.arxiv_id and self.arxiv_id.strip():
            return f"https://arxiv.org/abs/{self.arxiv_id.strip()}"
        return None

    def combined_text(self) -> str:
        """Return full text if available, otherwise title + abstract."""
        if self.full_text.strip():
            return self.full_text
        parts = [p for p in (self.title, self.abstract) if p and p.strip()]
        return "\n\n".join(parts)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Paper":
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


@dataclass
class EvidenceQuote:
    """Verbatim evidence anchor backing a detected research gap."""

    paper_id: str
    paper_title: str
    citation: str
    year: int | None
    section: str
    quote: str
    source: str
    url: str | None = None
    doi: str | None = None
    evidence_basis: str = "abstract_only"  # full_text | abstract_only

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceQuote":
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


@dataclass
class GapItem:
    """Single evidence-backed research gap with explicit status and provenance."""

    gap_id: str
    category: str  # explicit_limitation | future_work | open_problem | coverage_blind_spot | contradiction | evaluation_gap | temporal_gap | cross_topic_gap
    title: str
    summary: str
    severity_score: float  # internal ranking signal 0.0 - 100.0 (not a scientific novelty score)
    confidence: str  # high | medium | low
    facet: str = "general"
    status: str = "Unverified"  # Already addressed | Partially addressed | Potentially open | Unverified
    evidence_basis: str = "abstract_only"  # full_text | mixed | abstract_only
    paper_count: int = 1
    years_spanned: list[int] = field(default_factory=list)
    evidence: list[EvidenceQuote] = field(default_factory=list)
    evidence_limitations: list[str] = field(default_factory=list)
    suggested_questions: list[str] = field(default_factory=list)
    verification_steps: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CoverageMatrix:
    """Method x Context/Dataset/Domain coverage counts across a topic corpus."""

    methods: list[str] = field(default_factory=list)
    contexts: list[str] = field(default_factory=list)
    counts: dict[str, dict[str, int]] = field(default_factory=dict)
    method_support: dict[str, int] = field(default_factory=dict)
    context_support: dict[str, int] = field(default_factory=dict)
    method_papers: dict[str, list[str]] = field(default_factory=dict)
    context_papers: dict[str, list[str]] = field(default_factory=dict)
    mention_only_methods: dict[str, int] = field(default_factory=dict)
    mention_only_contexts: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TopicConfig:
    """Per-topic configuration stored in topics/<slug>/topic.json."""

    slug: str
    name: str
    description: str = ""
    queries: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=lambda: ["openalex", "arxiv", "crossref"])
    year_from: int | None = None
    year_to: int | None = None
    doc_types: list[str] = field(default_factory=list)
    profile: str | None = None
    custom_methods: list[str] = field(default_factory=list)
    custom_contexts: list[str] = field(default_factory=list)
    exclude_terms: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TopicConfig":
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


@dataclass
class SearchRunRecord:
    """Reproducible provenance log for a literature fetch execution."""

    searched_at: str
    query: str
    sources_requested: list[str] = field(default_factory=list)
    sources_succeeded: list[str] = field(default_factory=list)
    sources_failed: dict[str, str] = field(default_factory=dict)
    filters: dict[str, Any] = field(default_factory=dict)
    per_source_counts: dict[str, int] = field(default_factory=dict)
    raw_count: int = 0
    deduplicated_count: int = 0
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CorpusStats:
    """Factual provenance stats for the analyzed paper set."""

    total_papers: int = 0
    full_text_papers: int = 0
    abstract_only_papers: int = 0
    year_min: int | None = None
    year_max: int | None = None
    sources_breakdown: dict[str, int] = field(default_factory=dict)
    doc_types_breakdown: dict[str, int] = field(default_factory=dict)
    papers_with_limitations_section: int = 0
    papers_with_future_work_section: int = 0
    top_venues: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CorpusStats":
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


@dataclass
class GapReport:
    """Complete research-gap-only report for a topic."""

    topic_slug: str
    topic_name: str
    generated_at: str
    stats: CorpusStats
    gaps: list[GapItem] = field(default_factory=list)
    coverage_matrix: CoverageMatrix = field(default_factory=CoverageMatrix)
    evaluation_audit: dict[str, Any] = field(default_factory=dict)
    temporal_profile: dict[str, Any] = field(default_factory=dict)
    profile_used: str | None = None
    search_provenance: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic_slug": self.topic_slug,
            "topic_name": self.topic_name,
            "generated_at": self.generated_at,
            "profile_used": self.profile_used,
            "stats": self.stats.to_dict(),
            "search_provenance": self.search_provenance,
            "gaps": [g.to_dict() for g in self.gaps],
            "coverage_matrix": self.coverage_matrix.to_dict(),
            "evaluation_audit": self.evaluation_audit,
            "temporal_profile": self.temporal_profile,
        }


@dataclass
class CrossTopicReport:
    """Research-gap comparison report across multiple topics."""

    topic_slugs: list[str]
    topic_names: list[str]
    generated_at: str
    paper_counts: dict[str, int] = field(default_factory=dict)
    gaps: list[GapItem] = field(default_factory=list)
    method_transfer_summary: dict[str, Any] = field(default_factory=dict)
    shared_themes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic_slugs": self.topic_slugs,
            "topic_names": self.topic_names,
            "generated_at": self.generated_at,
            "paper_counts": self.paper_counts,
            "gaps": [g.to_dict() for g in self.gaps],
            "method_transfer_summary": self.method_transfer_summary,
            "shared_themes": self.shared_themes,
        }


@dataclass
class NoveltyMatch:
    """A paper overlapping directly, partially, or by background mention with a candidate topic."""

    paper_id: str
    title: str
    authors: list[str] = field(default_factory=list)
    citation: str = ""
    year: int | None = None
    venue: str = ""
    doi: str | None = None
    url: str | None = None
    evidence_basis: str = "abstract_only"  # full_text | abstract_only
    match_type: str = "used"  # used | mentioned_only
    matched_groups: list[str] = field(default_factory=list)
    mention_only_groups: list[str] = field(default_factory=list)
    missing_groups: list[str] = field(default_factory=list)
    what_they_did: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NoveltyCandidateAudit:
    """Evidence-grounded overlap and gap-status audit for a candidate research topic.

    Deliberately separates novelty/overlap signals, importance, feasibility, and
    evidence confidence instead of collapsing them into a single arbitrary score.
    """

    candidate_id: str
    title: str
    groups: list[str]
    total_papers_checked: int
    full_text_checked: int = 0
    abstract_only_checked: int = 0
    research_question: str = ""
    group_counts: dict[str, int] = field(default_factory=dict)
    mention_only_group_counts: dict[str, int] = field(default_factory=dict)
    exact_collision_count: int = 0
    mention_only_collision_count: int = 0
    near_neighbor_count: int = 0
    status: str = "Unverified"  # Already addressed | Partially addressed | Potentially open | Unverified
    novelty_assessment: str = ""
    importance_assessment: str = "Requires researcher domain evaluation"
    feasibility_assessment: str = "Requires tool and data verification"
    evidence_confidence: str = "low"  # high | medium | low
    evidence_confidence_reason: str = ""
    direct_overlaps: list[NoveltyMatch] = field(default_factory=list)
    mention_only_matches: list[NoveltyMatch] = field(default_factory=list)
    partial_overlaps: list[NoveltyMatch] = field(default_factory=list)
    neighbor_venues: dict[str, int] = field(default_factory=dict)
    queries_executed: list[str] = field(default_factory=list)
    sources_succeeded: list[str] = field(default_factory=list)
    sources_failed: dict[str, str] = field(default_factory=dict)
    confirmed_facts: list[str] = field(default_factory=list)
    interpretations_and_limits: list[str] = field(default_factory=list)
    how_proposed_differs: str = ""
    unanswered_questions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "title": self.title,
            "research_question": self.research_question,
            "groups": self.groups,
            "status": self.status,
            "assessment_dimensions": {
                "novelty": self.novelty_assessment,
                "importance": self.importance_assessment,
                "feasibility": self.feasibility_assessment,
                "evidence_confidence": self.evidence_confidence,
                "evidence_confidence_reason": self.evidence_confidence_reason,
            },
            "total_papers_checked": self.total_papers_checked,
            "full_text_checked": self.full_text_checked,
            "abstract_only_checked": self.abstract_only_checked,
            "group_counts": self.group_counts,
            "mention_only_group_counts": self.mention_only_group_counts,
            "exact_collision_count": self.exact_collision_count,
            "mention_only_collision_count": self.mention_only_collision_count,
            "near_neighbor_count": self.near_neighbor_count,
            "direct_overlaps": [m.to_dict() for m in self.direct_overlaps],
            "mention_only_matches": [m.to_dict() for m in self.mention_only_matches],
            "partial_overlaps": [m.to_dict() for m in self.partial_overlaps],
            "neighbor_venues": self.neighbor_venues,
            "queries_executed": self.queries_executed,
            "sources_succeeded": self.sources_succeeded,
            "sources_failed": self.sources_failed,
            "confirmed_facts": self.confirmed_facts,
            "interpretations_and_limits": self.interpretations_and_limits,
            "how_proposed_differs": self.how_proposed_differs,
            "unanswered_questions": self.unanswered_questions,
        }


@dataclass
class NoveltyAuditReport:
    """Batch or single-candidate evidence-grounded overlap and gap-status report."""

    generated_at: str
    sources_used: list[str]
    topics_included: list[str]
    candidates: list[NoveltyCandidateAudit] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    filters_applied: dict[str, Any] = field(default_factory=dict)
    profile_used: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "profile_used": self.profile_used,
            "sources_used": self.sources_used,
            "topics_included": self.topics_included,
            "filters_applied": self.filters_applied,
            "candidates": [c.to_dict() for c in self.candidates],
            "warnings": self.warnings,
        }
