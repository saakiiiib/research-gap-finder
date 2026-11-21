"""Cross-paper contradiction and conflicting-evidence detector.

Surfaces two types of contradiction gaps:
1. Explicit disagreement reports inside papers ("conflicting findings", "contrary to prior work").
2. Cross-paper polarity clashes where Paper A reports a positive/effective outcome and
   Paper B reports a negative/null/degraded outcome on highly overlapping concepts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..models import EvidenceQuote, GapItem, Paper
from .text_utils import (
    build_tfidf_vectors,
    cosine_similarity,
    split_sentences,
    tokenize_content,
    truncate_quote,
)

_EXPLICIT_CONFLICT_RE = re.compile(
    r"\b(?:"
    r"conflicting\s+(?:results?|findings?|evidence|reports?)|"
    r"contradict(?:s|ed|ing|ory)\s+(?:previous|prior|earlier|existing|other)?\s*(?:results?|findings?|evidence|studies|reports?)?|"
    r"mixed\s+(?:results?|findings?|evidence)|"
    r"inconsistent\s+(?:results?|findings?|evidence|across\s+studies)|"
    r"contrary\s+to\s+(?:previous|prior|earlier|existing|conventional)|"
    r"discrepanc(?:y|ies)\s+between|"
    r"divergent\s+(?:results?|findings?)|"
    r"no\s+consensus\s+(?:exists|has\s+been\s+reached|regarding|on)|"
    r"remains?\s+(?:controversial|debated|disputed)"
    r")\b",
    re.IGNORECASE,
)

_POSITIVE_OUTCOME_RE = re.compile(
    r"(?<!\bno\s)(?<!\bnot\s)(?<!\bnever\s)(?<!\bwithout\s)\b(?:"
    r"significantly\s+(?:improves?|outperforms?|increases?|reduces?\s+error|enhances?)|"
    r"substantially\s+(?:improves?|outperforms?)|"
    r"positively\s+(?:associated|correlated)\s+with|"
    r"effective\s+(?:in|for|at)\s+(?:improving|reducing|predicting|detecting)|"
    r"consistently\s+outperforms?|"
    r"statistically\s+significant\s+(?:improvement|gain|benefit|reduction)"
    r")\b",
    re.IGNORECASE,
)

_NEGATIVE_OUTCOME_RE = re.compile(
    r"\b(?:"
    r"no\s+(?:statistically\s+)?significant\s+(?:difference|improvement|effect|benefit|gain|association)|"
    r"does\s+not\s+(?:significantly\s+)?(?:improve|outperform|increase|reduce|benefit)|"
    r"did\s+not\s+(?:significantly\s+)?(?:improve|outperform|increase|reduce|benefit)|"
    r"fails?\s+to\s+(?:improve|outperform|generalize|surpass)|"
    r"negatively\s+(?:associated|correlated|impacts?|affects?)|"
    r"degrades?\s+(?:performance|accuracy|quality)|"
    r"underperforms?\s+(?:compared|relative|baseline)|"
    r"ineffective\s+(?:in|for|at|when)|"
    r"worse\s+than\s+(?:baseline|random|standard)"
    r")\b",
    re.IGNORECASE,
)


@dataclass
class _PolarClaim:
    paper: Paper
    section: str
    sentence: str
    polarity: str  # positive | negative
    tokens: set[str]


def analyze_contradictions(papers: list[Paper], max_gaps: int = 10) -> list[GapItem]:
    """Detect explicit field disagreements and cross-paper positive-vs-negative claim clashes."""
    gaps: list[GapItem] = []
    explicit_hits: list[tuple[Paper, str, str]] = []
    pos_claims: list[_PolarClaim] = []
    neg_claims: list[_PolarClaim] = []

    for paper in papers:
        sections = dict(paper.sections)
        if not sections:
            if paper.full_text:
                sections["body"] = paper.full_text
            elif paper.abstract:
                sections["abstract"] = paper.abstract

        for sec_name, sec_text in sections.items():
            if sec_name in ("references", "header"):
                continue
            for sent in split_sentences(sec_text):
                if _EXPLICIT_CONFLICT_RE.search(sent):
                    explicit_hits.append((paper, sec_name, sent))

                is_pos = bool(_POSITIVE_OUTCOME_RE.search(sent))
                is_neg = bool(_NEGATIVE_OUTCOME_RE.search(sent))
                # Ignore sentences containing both (often within-paper contrasts like "improves A but not B")
                if is_pos and not is_neg:
                    toks = set(tokenize_content(sent))
                    if len(toks) >= 4:
                        pos_claims.append(_PolarClaim(paper, sec_name, sent, "positive", toks))
                elif is_neg and not is_pos:
                    toks = set(tokenize_content(sent))
                    if len(toks) >= 4:
                        neg_claims.append(_PolarClaim(paper, sec_name, sent, "negative", toks))

    # 1. Cross-paper positive vs. negative polarity clashes
    if pos_claims and neg_claims:
        all_claim_texts = [c.sentence for c in pos_claims] + [c.sentence for c in neg_claims]
        vecs = build_tfidf_vectors(all_claim_texts)
        pos_vecs = vecs[: len(pos_claims)]
        neg_vecs = vecs[len(pos_claims) :]

        clash_candidates: list[tuple[float, _PolarClaim, _PolarClaim, list[str]]] = []
        used_paper_pairs: set[tuple[str, str]] = set()

        for i, pos in enumerate(pos_claims):
            for j, neg in enumerate(neg_claims):
                if pos.paper.paper_id == neg.paper.paper_id:
                    continue
                shared = sorted(pos.tokens & neg.tokens)
                if len(shared) < 3:
                    continue
                sim = cosine_similarity(pos_vecs[i], neg_vecs[j])
                if sim >= 0.24:
                    clash_candidates.append((sim, pos, neg, shared))

        clash_candidates.sort(key=lambda item: item[0], reverse=True)
        for sim, pos, neg, shared in clash_candidates:
            pair_key = tuple(sorted((pos.paper.paper_id, neg.paper.paper_id)))
            if pair_key in used_paper_pairs:
                continue
            used_paper_pairs.add(pair_key)

            shared_preview = ", ".join(shared[:4])
            score = min(92.0, 50.0 + sim * 55.0 + min(len(shared), 8) * 2.5)
            years = sorted({y for y in (pos.paper.year, neg.paper.year) if y is not None})
            ft_pair = sum(1 for p in (pos.paper, neg.paper) if p.has_full_text)
            ev_basis = "full_text" if ft_pair == 2 else ("mixed" if ft_pair == 1 else "abstract_only")
            gaps.append(
                GapItem(
                    gap_id="",
                    category="contradiction",
                    title=f"Conflicting findings on: {shared_preview}",
                    summary=(
                        f"{pos.paper.short_citation()} reports positive/effective results while "
                        f"{neg.paper.short_citation()} reports negative/null results on overlapping terms "
                        f"({shared_preview}; similarity {sim:.2f})."
                    ),
                    severity_score=round(score, 1),
                    confidence="high" if (sim >= 0.40 and ft_pair >= 1) else ("medium" if sim >= 0.30 else "low"),
                    facet="Cross-Paper Contradiction",
                    status="Potentially open" if ft_pair >= 1 else "Unverified",
                    evidence_basis=ev_basis,
                    paper_count=2,
                    years_spanned=years,
                    evidence=[
                        EvidenceQuote(
                            paper_id=pos.paper.paper_id,
                            paper_title=pos.paper.title,
                            citation=pos.paper.short_citation(),
                            year=pos.paper.year,
                            section=f"{pos.section} [positive claim]",
                            quote=truncate_quote(pos.sentence),
                            source=pos.paper.source,
                            url=pos.paper.resolved_url(),
                            doi=pos.paper.doi,
                            evidence_basis="full_text" if pos.paper.has_full_text else "abstract_only",
                        ),
                        EvidenceQuote(
                            paper_id=neg.paper.paper_id,
                            paper_title=neg.paper.title,
                            citation=neg.paper.short_citation(),
                            year=neg.paper.year,
                            section=f"{neg.section} [negative/null claim]",
                            quote=truncate_quote(neg.sentence),
                            source=neg.paper.source,
                            url=neg.paper.resolved_url(),
                            doi=neg.paper.doi,
                            evidence_basis="full_text" if neg.paper.has_full_text else "abstract_only",
                        ),
                    ],
                    evidence_limitations=(
                        ["Derived from abstract-only text; verify whether experimental conditions differed between both studies."]
                        if ft_pair == 0
                        else ["Verify whether differing materials, datasets, or protocols explain the apparent clash."]
                    ),
                    suggested_questions=[
                        f"What experimental condition, dataset, or methodological difference explains the conflicting outcomes on {shared_preview} between {pos.paper.short_citation()} and {neg.paper.short_citation()}?"
                    ],
                    verification_steps=[
                        "Compare datasets, hyperparameters/protocols, sample sizes, and evaluation metrics between both papers.",
                        "Design a controlled replication holding confounders fixed to establish boundary conditions.",
                    ],
                    metadata={"similarity": round(sim, 3), "shared_terms": shared[:8]},
                )
            )
            if len(gaps) >= max_gaps // 2 + 2:
                break

    # 2. Explicit literature conflict / mixed-evidence mentions
    seen_papers: set[str] = set()
    for paper, sec_name, sent in explicit_hits:
        if paper.paper_id in seen_papers:
            continue
        seen_papers.add(paper.paper_id)
        score = 68.0 if sec_name in ("discussion", "limitations", "conclusion", "abstract") else 56.0
        ev_basis = "full_text" if paper.has_full_text else "abstract_only"
        gaps.append(
            GapItem(
                gap_id="",
                category="contradiction",
                title=f"Explicit literature conflict noted by {paper.short_citation()}",
                summary=truncate_quote(sent, 260),
                severity_score=score,
                confidence="medium" if paper.has_full_text else "low",
                facet="Disputed / Mixed Evidence",
                status="Potentially open" if paper.has_full_text else "Unverified",
                evidence_basis=ev_basis,
                paper_count=1,
                years_spanned=[paper.year] if paper.year else [],
                evidence=[
                    EvidenceQuote(
                        paper_id=paper.paper_id,
                        paper_title=paper.title,
                        citation=paper.short_citation(),
                        year=paper.year,
                        section=sec_name,
                        quote=truncate_quote(sent),
                        source=paper.source,
                        url=paper.resolved_url(),
                        doi=paper.doi,
                        evidence_basis=ev_basis,
                    )
                ],
                evidence_limitations=["Single-paper report of mixed evidence; trace the cited primary studies to verify."],
                suggested_questions=[
                    f"What moderating variables or study-design differences drive the conflicting evidence highlighted by {paper.short_citation()}?"
                ],
                verification_steps=[
                    "Trace the cited papers behind this conflict statement to identify the exact methodological divergence.",
                ],
                metadata={"type": "explicit_conflict"},
            )
        )
        if len(gaps) >= max_gaps:
            break

    gaps.sort(key=lambda g: g.severity_score, reverse=True)
    return gaps[:max_gaps]
