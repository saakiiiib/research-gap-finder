"""Data models for legal paper resolution across OA, preprint, and library routes."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class PaperQuery:
    """Normalized query representing a scholarly paper to locate legally."""

    raw_input: str
    doi: str | None = None
    arxiv_id: str | None = None
    pmcid: str | None = None
    pmid: str | None = None
    title: str | None = None
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    publisher: str | None = None
    canonical_url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AccessCandidate:
    """A single verified legal open-access or authorized-access route to a paper."""

    provider: str
    url: str
    url_type: str  # "pdf" | "xml" | "landing_page" | "institutional_proxy" | "publisher_tdm"
    oa_status: str = "open_access"  # "gold" | "green" | "hybrid" | "bronze" | "diamond" | "preprint" | "institutional" | "tdm"
    version: str = "unknown"  # "publishedVersion" | "acceptedVersion" | "submittedVersion" | "unknown"
    host_type: str = "unknown"  # "publisher" | "repository" | "preprint" | "library_proxy" | "tdm_api"
    license: str | None = None
    repository_name: str | None = None
    is_direct_pdf: bool = False
    score: int = 0
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProviderOutcome:
    """Audit trail of a single provider query during resolution."""

    provider: str
    status: str  # "found" | "not_found" | "skipped" | "rate_limited" | "unavailable" | "error"
    candidates_found: int = 0
    elapsed_ms: int = 0
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ResolutionResult:
    """Complete legal resolution dossier for a single paper."""

    query: PaperQuery
    oa_found: bool
    best_candidate: AccessCandidate | None
    candidates: list[AccessCandidate] = field(default_factory=list)
    institutional_links: list[AccessCandidate] = field(default_factory=list)
    tdm_hints: list[str] = field(default_factory=list)
    provider_outcomes: list[ProviderOutcome] = field(default_factory=list)
    downloaded_pdf_path: str | None = None
    download_error: str | None = None
    author_request_draft: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query.to_dict(),
            "oa_found": self.oa_found,
            "best_candidate": self.best_candidate.to_dict() if self.best_candidate else None,
            "candidates": [c.to_dict() for c in self.candidates],
            "institutional_links": [c.to_dict() for c in self.institutional_links],
            "tdm_hints": list(self.tdm_hints),
            "provider_outcomes": [p.to_dict() for p in self.provider_outcomes],
            "downloaded_pdf_path": self.downloaded_pdf_path,
            "download_error": self.download_error,
            "author_request_draft": self.author_request_draft,
        }
