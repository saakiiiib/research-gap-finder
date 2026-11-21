"""Core data models for papers, evidence quotes, coverage matrices, and gap reports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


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
        # Extract surname if full name is provided
        parts = first_author.replace(",", " ").split()
        surname = parts[-1] if "," not in first_author and parts else (parts[0] if parts else "Unknown")
        if len(self.authors) > 1:
            author_str = f"{surname} et al."
        else:
            author_str = surname
        year_str = str(self.year) if self.year else "n.d."
        return f"{author_str}, {year_str}"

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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class GapItem:
    """Single evidence-backed research gap."""

    gap_id: str
    category: str  # explicit_limitation | future_work | open_problem | coverage_blind_spot | contradiction | evaluation_gap | temporal_gap | cross_topic_gap
    title: str
    summary: str
    severity_score: float  # 0.0 - 100.0
    confidence: str  # high | medium | low
    facet: str = "general"
    paper_count: int = 1
    years_spanned: list[int] = field(default_factory=list)
    evidence: list[EvidenceQuote] = field(default_factory=list)
    suggested_questions: list[str] = field(default_factory=list)
    verification_steps: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        return data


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
class CorpusStats:
    """Factual provenance stats for the analyzed paper set."""

    total_papers: int = 0
    full_text_papers: int = 0
    abstract_only_papers: int = 0
    year_min: int | None = None
    year_max: int | None = None
    sources_breakdown: dict[str, int] = field(default_factory=dict)
    papers_with_limitations_section: int = 0
    papers_with_future_work_section: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic_slug": self.topic_slug,
            "topic_name": self.topic_name,
            "generated_at": self.generated_at,
            "stats": self.stats.to_dict(),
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
