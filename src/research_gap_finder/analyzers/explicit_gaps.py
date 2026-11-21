"""Explicit research gap miner: limitations, future work, and field-wide open problems.

Carefully separates genuine unresolved gaps from prior-work motivation statements
where a paper claims to have solved an earlier limitation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..models import EvidenceQuote, GapItem, Paper
from .text_utils import (
    build_tfidf_vectors,
    classify_gap_facet,
    cosine_similarity,
    split_sentences,
    top_shared_terms,
    truncate_quote,
)

# Phrases indicating the paper claims to SOLVE a prior gap (suppress in Intro/Abstract/Related Work/Methods/Experiments)
_SOLVED_CLAIM_RE = re.compile(
    r"\b(?:"
    r"to\s+(?:address|overcome|bridge|fill|resolve|mitigate|tackle|close)\s+(?:this|these|such|the)\s+"
    r"(?:gap|gaps|limitation|limitations|challenge|challenges|shortcoming|issue|problem)s?|"
    r"(?:we|this\s+paper|this\s+study|our\s+(?:work|method|model|framework|approach|system))\s+"
    r"(?:proposes?|introduces?|presents?|overcomes?|bridges?|fills?|resolves?|solves?|alleviates?|eliminates?)|"
    r"unlike\s+(?:prior|previous|existing|traditional|conventional)\s+(?:work|works|methods?|models?|studies|approaches|graphs?|systems?)|"
    r"(?:partially\s+)?(?:offset(?:ting|s)?|overcom(?:ing|es?)|mitigat(?:ing|es?))\s+(?:this|these|such)\s+limitations?|"
    r"empirically\s+substantiates?\s+our\s+hypothesis"
    r")\b",
    re.IGNORECASE,
)

# Vacuous signpost sentences that announce a section without stating an actual gap
_SIGNPOST_NOISE_RE = re.compile(
    r"(?:"
    r"\bpresents?\s+(?:certain|several|some)\s+limitations?\s*\.?$|"
    r"\bwe\s+(?:now\s+)?discuss\s+(?:the\s+)?(?:limitations?|future\s+work)\b|"
    r"\bstrengths?\s+and\s+weaknesses?\s+of\s+(?:both|each|these)\s+(?:approaches?|methods?|models?)\b|"
    r"\bwe\s+hope\s+(?:that\s+)?(?:our|this)\s+(?:work|study|studies|paper)\s+will\s+inspire\b"
    r")",
    re.IGNORECASE,
)

# Self-scoping cues that override suppression even outside Limitations section
_SELF_UNRESOLVED_RE = re.compile(
    r"\b(?:"
    r"(?:our|this)\s+(?:study|paper|work|method|model|approach|framework|analysis|evaluation|dataset)\s+"
    r"(?:is\s+limited|has\s+(?:several\s+)?limitations?|does\s+not|cannot|fails?\s+to|struggles?\s+to|"
    r"only\s+(?:considers?|evaluates?|focuses?|covers?|tests?)|assumes?|relies?\s+on|lacks?)|"
    r"we\s+(?:leave|defer|did\s+not|do\s+not|were\s+unable\s+to|acknowledge\s+that|"
    r"restrict(?:ed)?\s+our|focus(?:ed)?\s+only\s+on)|"
    r"a\s+(?:key|main|major|primary|notable|important)\s+limitation\s+of\s+(?:our|this)"
    r")\b",
    re.IGNORECASE,
)

_LIMITATION_CUES: list[re.Pattern[str]] = [
    re.compile(r"\b(?:limitation|limitations|drawback|drawbacks|shortcoming|shortcomings|weakness|weaknesses|caveat|caveats|bottleneck|bottlenecks)\b", re.IGNORECASE),
    re.compile(r"\b(?:limited\s+to|restricted\s+to|constrained\s+by|hindered\s+by|hampered\s+by|impeded\s+by)\b", re.IGNORECASE),
    re.compile(r"\b(?:fails?\s+to|struggles?\s+(?:to|with)|cannot\s+(?:generalize|handle|capture|scale|guarantee|account)|unable\s+to\s+(?:generalize|handle|capture|establish))\b", re.IGNORECASE),
    re.compile(r"\b(?:does\s+not\s+(?:account\s+for|capture|generalize|address|consider|support|guarantee)|did\s+not\s+(?:account\s+for|evaluate|test|include|measure))\b", re.IGNORECASE),
    re.compile(r"\b(?:small\s+sample\s+size|lack\s+of\s+(?:ground\s+truth|labeled\s+data|external\s+validation|longitudinal\s+data|standardized)|selection\s+bias|confounding\s+factors?|threat(?:s)?\s+to\s+validity)\b", re.IGNORECASE),
    re.compile(r"\b(?:sensitive\s+to|degrades?\s+(?:significantly\s+)?(?:under|when|with)|prone\s+to\s+(?:error|hallucination|overfitting|bias|failure)|high\s+computational\s+(?:cost|overhead))\b", re.IGNORECASE),
]

_FUTURE_WORK_CUES: list[re.Pattern[str]] = [
    re.compile(r"\b(?:future\s+(?:work|research|studies|study|directions?|efforts?|investigations?))\b", re.IGNORECASE),
    re.compile(r"\b(?:we\s+(?:leave|defer)\s+.{2,80}\s+(?:to|for)\s+future|left\s+(?:to|for)\s+future\s+work)\b", re.IGNORECASE),
    re.compile(r"\b(?:remains?\s+to\s+be\s+(?:seen|explored|investigated|studied|validated|determined|established|tested))\b", re.IGNORECASE),
    re.compile(r"\b(?:warrants?\s+further\s+(?:study|research|investigation|exploration|validation)|further\s+(?:research|study|work|validation)\s+is\s+(?:needed|required|necessary|warranted))\b", re.IGNORECASE),
    re.compile(r"\b(?:promising\s+(?:avenue|direction)s?\s+for\s+future|next\s+step(?:s)?\s+(?:is|are|would\s+be)\s+to|open\s+avenue)\b", re.IGNORECASE),
]

_OPEN_PROBLEM_CUES: list[re.Pattern[str]] = [
    re.compile(r"\b(?:remains?\s+(?:an?\s+)?(?:open|unsolved|unresolved|major|critical|fundamental|persistent|key)\s+(?:problem|question|challenge|issue|gap))\b", re.IGNORECASE),
    re.compile(r"\b(?:still\s+(?:poorly\s+understood|lacking|unresolved|unsolved|an\s+open\s+(?:question|problem|challenge)))\b", re.IGNORECASE),
    re.compile(r"\b(?:little\s+is\s+known\s+about|poorly\s+understood|largely\s+unexplored|under(?:-|\s)?explored|under(?:-|\s)?studied|under(?:-|\s)?researched|rarely\s+(?:studied|investigated|evaluated|examined))\b", re.IGNORECASE),
    re.compile(r"\b(?:no\s+(?:clear\s+)?consensus\s+(?:exists|on|regarding)|scarce\s+evidence|paucity\s+of|dearth\s+of|research\s+gap|knowledge\s+gap|evidence\s+gap)\b", re.IGNORECASE),
]

_SECTION_AUTHORITY: dict[str, float] = {
    "limitations": 1.0,
    "future_work": 1.0,
    "conclusion": 0.85,
    "discussion": 0.80,
    "abstract": 0.65,
    "results": 0.55,
    "experiments": 0.50,
    "methodology": 0.45,
    "body": 0.45,
    "introduction": 0.35,
    "related_work": 0.35,
}


@dataclass
class _CandidateSentence:
    category: str  # explicit_limitation | future_work | open_problem
    paper: Paper
    section: str
    sentence: str
    cue_hits: int
    authority: float


def _match_count(patterns: list[re.Pattern[str]], text: str) -> int:
    return sum(1 for pat in patterns if pat.search(text))


def _classify_sentence(sentence: str, section: str) -> tuple[str, int] | None:
    """Determine if `sentence` expresses an unresolved explicit gap and its category."""
    if _SIGNPOST_NOISE_RE.search(sentence):
        return None

    lim_hits = _match_count(_LIMITATION_CUES, sentence)
    fut_hits = _match_count(_FUTURE_WORK_CUES, sentence)
    opn_hits = _match_count(_OPEN_PROBLEM_CUES, sentence)

    # Inside dedicated Limitations or Future Work sections, moderate signals still qualify
    in_lim_sec = section == "limitations"
    in_fut_sec = section == "future_work"

    if lim_hits == 0 and fut_hits == 0 and opn_hits == 0:
        if in_lim_sec and len(sentence) >= 50:
            # Capture substantive statements inside a dedicated Limitations section
            if re.search(r"\b(?:only|assume|however|not|cannot|may|might|could|risk|bias|cost|limit|restrict|depend)\b", sentence, re.IGNORECASE):
                return ("explicit_limitation", 1)
        if in_fut_sec and len(sentence) >= 50:
            if re.search(r"\b(?:will|should|could|plan|extend|explore|investigate|improve|scale|apply|integrate)\b", sentence, re.IGNORECASE):
                return ("future_work", 1)
        return None

    # Suppress solved-motivation or baseline-comparison claims unless self-scoping
    if section not in ("limitations", "future_work"):
        if _SOLVED_CLAIM_RE.search(sentence) and not _SELF_UNRESOLVED_RE.search(sentence):
            # Allow pure open_problem or explicit future_work endings in abstracts/discussions
            if fut_hits == 0 and not (section == "abstract" and opn_hits > 0 and "we " not in sentence.lower()):
                return None

    # Prioritize Future Work cues first (often co-occur with limitation words)
    if fut_hits > 0 and (in_fut_sec or fut_hits >= lim_hits):
        return ("future_work", fut_hits + (1 if in_fut_sec else 0))

    if opn_hits > 0 and opn_hits >= lim_hits and not in_lim_sec:
        return ("open_problem", opn_hits)

    if lim_hits > 0:
        # In early sections without self-scoping, require stronger evidence to avoid noise
        if section in ("introduction", "related_work") and not _SELF_UNRESOLVED_RE.search(sentence):
            if opn_hits > 0:
                return ("open_problem", opn_hits)
            if lim_hits < 2:
                return None
        return ("explicit_limitation", lim_hits + (1 if in_lim_sec else 0))

    if opn_hits > 0:
        return ("open_problem", opn_hits)

    return None


def _build_research_question(category: str, facet: str, keywords: list[str]) -> str:
    topic_focus = ", ".join(keywords[:3]) if keywords else facet.lower()
    if category == "future_work":
        return f"How can a focused empirical or methodological study close the repeatedly deferred future work around {topic_focus} ({facet})?"
    if category == "open_problem":
        return f"What controlled evidence or theoretical model is needed to resolve the open problem involving {topic_focus} ({facet})?"
    return f"How can the recurring limitation concerning {topic_focus} ({facet}) be mitigated without sacrificing core performance or validity?"


def _cluster_candidates(
    candidates: list[_CandidateSentence],
    category: str,
    similarity_threshold: float = 0.24,
) -> list[GapItem]:
    """Cluster similar gap sentences across papers into deduplicated GapItems."""
    if not candidates:
        return []

    vectors = build_tfidf_vectors([c.sentence for c in candidates])
    # Sort so highest-authority / highest-cue sentences seed clusters first
    order = sorted(
        range(len(candidates)),
        key=lambda i: (candidates[i].authority, candidates[i].cue_hits, candidates[i].paper.year or 0),
        reverse=True,
    )

    clusters: list[list[int]] = []
    cluster_reps: list[dict[str, float]] = []

    for idx in order:
        vec = vectors[idx]
        best_cluster = -1
        best_sim = 0.0
        for c_idx, rep_vec in enumerate(cluster_reps):
            sim = cosine_similarity(vec, rep_vec)
            if sim > best_sim:
                best_sim = sim
                best_cluster = c_idx

        if best_cluster >= 0 and best_sim >= similarity_threshold:
            clusters[best_cluster].append(idx)
        else:
            clusters.append([idx])
            cluster_reps.append(vec)

    # Convert clusters to ranked GapItems
    items: list[GapItem] = []
    max_year = max((c.paper.year for c in candidates if c.paper.year), default=2026)

    for cluster in clusters:
        members = [candidates[i] for i in cluster]
        # Keep at most 2 best quotes per paper within the same cluster
        per_paper: dict[str, list[_CandidateSentence]] = {}
        for m in members:
            per_paper.setdefault(m.paper.paper_id, []).append(m)

        distinct_papers = len(per_paper)
        years = sorted({m.paper.year for m in members if m.paper.year is not None})
        avg_authority = sum(m.authority for m in members) / len(members)
        full_text_backing = sum(1 for pid, ms in per_paper.items() if ms[0].paper.has_full_text)
        latest_year = max(years) if years else max_year
        recency_bonus = 12.0 if latest_year >= max_year - 1 else (6.0 if latest_year >= max_year - 3 else 0.0)
        persistence_bonus = 10.0 if len(years) >= 2 and (years[-1] - years[0]) >= 1 else 0.0

        # Composite 0-100 severity score rewarding multi-paper recurrence & high-authority sections
        severity = min(
            98.0,
            24.0
            + min(distinct_papers * 14.0, 42.0)
            + avg_authority * 16.0
            + recency_bonus
            + persistence_bonus
            + (6.0 if full_text_backing > 0 else 0.0),
        )

        if distinct_papers >= 3 or (distinct_papers >= 2 and avg_authority >= 0.8):
            confidence = "high"
        elif distinct_papers >= 2 or avg_authority >= 0.85:
            confidence = "medium"
        else:
            confidence = "low"

        lead = members[0]
        all_texts = [m.sentence for m in members]
        facet = classify_gap_facet(" ".join(all_texts))
        keywords = top_shared_terms(all_texts, limit=4)

        if distinct_papers >= 2:
            kw_label = ", ".join(keywords[:3]) if keywords else facet
            prefix = {
                "explicit_limitation": "Recurring limitation",
                "future_work": "Repeatedly deferred future work",
                "open_problem": "Persistent open problem",
            }[category]
            title = f"{prefix} ({facet}): {kw_label}"
            summary = (
                f"Identified across {distinct_papers} papers"
                + (f" ({years[0]}-{years[-1]})" if len(years) >= 2 else (f" ({years[0]})" if years else ""))
                + f". Lead signal: {truncate_quote(lead.sentence, 210)}"
            )
        else:
            title = f"{facet}: {truncate_quote(lead.sentence, 95)}"
            summary = truncate_quote(lead.sentence, 260)

        # Select top distinct-paper evidence quotes (up to 5)
        evidence: list[EvidenceQuote] = []
        ordered_papers = sorted(
            per_paper.values(),
            key=lambda ms: (ms[0].authority, ms[0].paper.year or 0, ms[0].cue_hits),
            reverse=True,
        )
        for ms in ordered_papers[:5]:
            best = max(ms, key=lambda x: (x.authority, x.cue_hits))
            p = best.paper
            evidence.append(
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section=best.section,
                    quote=truncate_quote(best.sentence),
                    source=p.source,
                    url=p.url,
                )
            )

        rq = _build_research_question(category, facet, keywords)
        verify_steps = [
            f"Check papers published after {latest_year} targeting {', '.join(keywords[:3]) or facet.lower()} to verify the gap remains unclosed.",
            "Inspect full PDFs of the cited papers to confirm whether the constraint is fundamental or an implementation detail.",
        ]

        items.append(
            GapItem(
                gap_id="",  # Assigned deterministically by pipeline
                category=category,
                title=title,
                summary=summary,
                severity_score=round(severity, 1),
                confidence=confidence,
                facet=facet,
                paper_count=distinct_papers,
                years_spanned=years,
                evidence=evidence,
                suggested_questions=[rq],
                verification_steps=verify_steps,
                metadata={"keywords": keywords, "cluster_size": len(members)},
            )
        )

    items.sort(key=lambda g: (g.severity_score, g.paper_count), reverse=True)
    return items


def analyze_explicit_gaps(papers: list[Paper], max_per_category: int = 12) -> list[GapItem]:
    """Mine explicit limitations, future work, and field-wide open problems from all papers."""
    by_category: dict[str, list[_CandidateSentence]] = {
        "explicit_limitation": [],
        "future_work": [],
        "open_problem": [],
    }

    for paper in papers:
        sections = dict(paper.sections)
        if not sections:
            if paper.full_text:
                sections["body"] = paper.full_text
            elif paper.abstract:
                sections["abstract"] = paper.abstract

        seen_in_paper: set[str] = set()
        for sec_name, sec_text in sections.items():
            # Critical: never mine References/Bibliography or header author blocks
            if sec_name in ("references", "header"):
                continue
            authority = _SECTION_AUTHORITY.get(sec_name, 0.45)
            for sent in split_sentences(sec_text):
                norm_key = sent.lower()[:120]
                if norm_key in seen_in_paper:
                    continue
                classified = _classify_sentence(sent, sec_name)
                if classified is None:
                    continue
                category, cue_hits = classified
                seen_in_paper.add(norm_key)
                by_category[category].append(
                    _CandidateSentence(
                        category=category,
                        paper=paper,
                        section=sec_name,
                        sentence=sent,
                        cue_hits=cue_hits,
                        authority=authority,
                    )
                )

    results: list[GapItem] = []
    for cat in ("explicit_limitation", "future_work", "open_problem"):
        clustered = _cluster_candidates(by_category[cat], category=cat)
        results.extend(clustered[:max_per_category])
    return results
