"""Explicit research gap miner: limitations, future work, and field-wide open problems.

Carefully separates genuine unresolved gaps from prior-work motivation statements,
distinguishes full-text vs abstract-only evidence, and cross-checks older limitations
against newer papers in the same corpus that explicitly claim to resolve them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..models import EvidenceQuote, GapItem, Paper
from ..profiles import ResearchProfile
from .text_utils import (
    build_tfidf_vectors,
    classify_gap_facet,
    cosine_similarity,
    split_sentences,
    tokenize_content,
    top_shared_terms,
    truncate_quote,
)

# Phrases indicating the paper claims to SOLVE a prior gap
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

# Resolution claim patterns used to detect when a NEWER paper explicitly addresses an OLDER gap
_RESOLUTION_CLAIM_RE = re.compile(
    r"\b(?:"
    r"(?:we|this\s+(?:paper|study|work)|our\s+(?:method|model|framework|approach|system))\s+"
    r"(?:overcomes?|resolves?|solves?|bridges?|closes?|addresses?|eliminates?|mitigates?|demonstrates?\s+successful)|"
    r"successfully\s+(?:overcomes?|resolves?|solves?|bridges?|eliminates?|mitigates?|generalizes?|scales?)"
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


@dataclass
class _ResolutionClaim:
    paper: Paper
    section: str
    sentence: str
    tokens: set[str]


def _match_count(patterns: list[re.Pattern[str]], text: str) -> int:
    return sum(1 for pat in patterns if pat.search(text))


def _classify_sentence(sentence: str, section: str) -> tuple[str, int] | None:
    """Determine if `sentence` expresses an unresolved explicit gap and its category."""
    if _SIGNPOST_NOISE_RE.search(sentence):
        return None

    lim_hits = _match_count(_LIMITATION_CUES, sentence)
    fut_hits = _match_count(_FUTURE_WORK_CUES, sentence)
    opn_hits = _match_count(_OPEN_PROBLEM_CUES, sentence)

    in_lim_sec = section == "limitations"
    in_fut_sec = section == "future_work"

    if lim_hits == 0 and fut_hits == 0 and opn_hits == 0:
        if in_lim_sec and len(sentence) >= 50:
            if re.search(r"\b(?:only|assume|however|not|cannot|may|might|could|risk|bias|cost|limit|restrict|depend)\b", sentence, re.IGNORECASE):
                return ("explicit_limitation", 1)
        if in_fut_sec and len(sentence) >= 50:
            if re.search(r"\b(?:will|should|could|plan|extend|explore|investigate|improve|scale|apply|integrate)\b", sentence, re.IGNORECASE):
                return ("future_work", 1)
        return None

    if section not in ("limitations", "future_work"):
        if _SOLVED_CLAIM_RE.search(sentence) and not _SELF_UNRESOLVED_RE.search(sentence):
            if fut_hits == 0 and not (section == "abstract" and opn_hits > 0 and "we " not in sentence.lower()):
                return None

    if fut_hits > 0 and (in_fut_sec or fut_hits >= lim_hits):
        return ("future_work", fut_hits + (1 if in_fut_sec else 0))

    if opn_hits > 0 and opn_hits >= lim_hits and not in_lim_sec:
        return ("open_problem", opn_hits)

    if lim_hits > 0:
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


def _find_later_resolutions(
    gap_text: str,
    gap_paper_ids: set[str],
    latest_gap_year: int | None,
    resolutions: list[_ResolutionClaim],
) -> list[dict[str, object]]:
    """Check whether newer papers in the corpus explicitly claim to address this gap."""
    if not resolutions or latest_gap_year is None:
        return []
    eligible = [
        r for r in resolutions
        if r.paper.paper_id not in gap_paper_ids
        and r.paper.year is not None
        and r.paper.year > latest_gap_year
    ]
    if not eligible:
        return []

    gap_tokens = set(tokenize_content(gap_text))
    if len(gap_tokens) < 2:
        return []

    vecs = build_tfidf_vectors([gap_text] + [r.sentence for r in eligible])
    gap_vec = vecs[0]
    matches: list[tuple[float, _ResolutionClaim]] = []
    seen_pids: set[str] = set()

    for idx, res in enumerate(eligible):
        shared = gap_tokens & res.tokens
        if len(shared) < 2:
            continue
        sim = cosine_similarity(gap_vec, vecs[idx + 1])
        if sim >= 0.26:
            matches.append((sim, res))

    matches.sort(key=lambda x: (x[1].paper.year or 0, x[0]), reverse=True)
    out: list[dict[str, object]] = []
    for sim, res in matches:
        if res.paper.paper_id in seen_pids:
            continue
        seen_pids.add(res.paper.paper_id)
        out.append(
            {
                "paper_id": res.paper.paper_id,
                "citation": res.paper.short_citation(),
                "title": res.paper.title,
                "year": res.paper.year,
                "doi": res.paper.doi,
                "url": res.paper.resolved_url(),
                "section": res.section,
                "quote": truncate_quote(res.sentence, 220),
                "similarity": round(sim, 3),
                "evidence_basis": "full_text" if res.paper.has_full_text else "abstract_only",
            }
        )
        if len(out) >= 3:
            break
    return out


def _cluster_candidates(
    candidates: list[_CandidateSentence],
    category: str,
    resolutions: list[_ResolutionClaim],
    extra_facets: dict[str, list[str]] | None = None,
    similarity_threshold: float = 0.24,
) -> list[GapItem]:
    """Cluster similar gap sentences across papers into deduplicated GapItems."""
    if not candidates:
        return []

    vectors = build_tfidf_vectors([c.sentence for c in candidates])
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

    items: list[GapItem] = []
    max_year = max((c.paper.year for c in candidates if c.paper.year), default=2026)

    for cluster in clusters:
        members = [candidates[i] for i in cluster]
        per_paper: dict[str, list[_CandidateSentence]] = {}
        for m in members:
            per_paper.setdefault(m.paper.paper_id, []).append(m)

        distinct_papers = len(per_paper)
        years = sorted({m.paper.year for m in members if m.paper.year is not None})
        avg_authority = sum(m.authority for m in members) / len(members)
        full_text_backing = sum(1 for ms in per_paper.values() if ms[0].paper.has_full_text)
        latest_year = max(years) if years else None

        ev_basis = (
            "full_text"
            if full_text_backing == distinct_papers
            else ("mixed" if full_text_backing > 0 else "abstract_only")
        )

        recency_bonus = 12.0 if (latest_year and latest_year >= max_year - 1) else (6.0 if (latest_year and latest_year >= max_year - 3) else 0.0)
        persistence_bonus = 10.0 if len(years) >= 2 and (years[-1] - years[0]) >= 1 else 0.0

        severity = min(
            98.0,
            24.0
            + min(distinct_papers * 14.0, 42.0)
            + avg_authority * 16.0
            + recency_bonus
            + persistence_bonus
            + (6.0 if full_text_backing > 0 else 0.0),
        )

        # Weak-evidence guard: abstract-only single-paper signals cannot be high confidence
        if full_text_backing >= 2 and (distinct_papers >= 3 or (distinct_papers >= 2 and avg_authority >= 0.8)):
            confidence = "high"
        elif distinct_papers >= 2 or (full_text_backing >= 1 and avg_authority >= 0.85):
            confidence = "medium"
        else:
            confidence = "low"

        lead = members[0]
        all_texts = [m.sentence for m in members]
        facet = classify_gap_facet(" ".join(all_texts), extra_facets=extra_facets)
        keywords = top_shared_terms(all_texts, limit=4)

        # Cross-check against newer papers claiming to resolve this limitation
        later_res = _find_later_resolutions(
            gap_text=" ".join(all_texts[:3]),
            gap_paper_ids=set(per_paper.keys()),
            latest_gap_year=latest_year,
            resolutions=resolutions,
        )

        limits: list[str] = []
        if ev_basis == "abstract_only":
            limits.append("Derived from abstract-only text; verify full papers before concluding this limitation remains unaddressed.")
        elif ev_basis == "mixed":
            limits.append(f"Mixed evidence: {full_text_backing}/{distinct_papers} citing paper(s) have full text parsed.")
        if distinct_papers == 1:
            limits.append("Supported by a single paper in this sample; confirm whether other studies report the same bottleneck.")

        if len(later_res) >= 2:
            status = "Already addressed"
            severity = max(15.0, severity - 35.0)
            limits.append(
                f"Potentially superseded: {len(later_res)} newer paper(s) in this corpus explicitly report addressing this issue "
                f"({', '.join(str(r['citation']) for r in later_res)})."
            )
        elif len(later_res) == 1:
            status = "Partially addressed"
            severity = max(25.0, severity - 18.0)
            limits.append(
                f"Partially addressed by newer work in this corpus: {later_res[0]['citation']} — verify what sub-problem remains."
            )
        elif distinct_papers >= 2 and (full_text_backing >= 1 or avg_authority >= 0.75):
            status = "Potentially open"
        else:
            status = "Unverified"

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
                + f" [{ev_basis}]. Lead signal: {truncate_quote(lead.sentence, 210)}"
            )
        else:
            title = f"{facet}: {truncate_quote(lead.sentence, 95)}"
            summary = truncate_quote(lead.sentence, 260)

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
                    url=p.resolved_url(),
                    doi=p.doi,
                    evidence_basis="full_text" if p.has_full_text else "abstract_only",
                )
            )

        rq = _build_research_question(category, facet, keywords)
        check_year = latest_year or max_year
        verify_steps = [
            f"Check papers published after {check_year} targeting {', '.join(keywords[:3]) or facet.lower()} to verify whether the gap remains unclosed.",
            "Inspect full PDFs of cited papers to confirm whether the constraint is fundamental or implementation-specific.",
        ]
        if later_res:
            verify_steps.insert(
                0,
                f"Read newer resolution candidate(s) ({', '.join(str(r['citation']) for r in later_res)}) to verify if this older gap is already solved.",
            )

        items.append(
            GapItem(
                gap_id="",
                category=category,
                title=title,
                summary=summary,
                severity_score=round(severity, 1),
                confidence=confidence,
                facet=facet,
                status=status,
                evidence_basis=ev_basis,
                paper_count=distinct_papers,
                years_spanned=years,
                evidence=evidence,
                evidence_limitations=limits,
                suggested_questions=[rq],
                verification_steps=verify_steps,
                metadata={
                    "keywords": keywords,
                    "cluster_size": len(members),
                    "full_text_papers": full_text_backing,
                    "potential_later_resolutions": later_res,
                },
            )
        )

    items.sort(key=lambda g: (g.severity_score, g.paper_count), reverse=True)
    return items


def analyze_explicit_gaps(
    papers: list[Paper],
    profile: ResearchProfile | None = None,
    max_per_category: int = 12,
) -> list[GapItem]:
    """Mine explicit limitations, future work, and open problems, with newer-paper superseding checks."""
    by_category: dict[str, list[_CandidateSentence]] = {
        "explicit_limitation": [],
        "future_work": [],
        "open_problem": [],
    }
    resolution_claims: list[_ResolutionClaim] = []

    for paper in papers:
        sections = dict(paper.sections)
        if not sections:
            if paper.full_text:
                sections["body"] = paper.full_text
            elif paper.abstract:
                sections["abstract"] = paper.abstract

        seen_in_paper: set[str] = set()
        for sec_name, sec_text in sections.items():
            if sec_name in ("references", "header"):
                continue
            authority = _SECTION_AUTHORITY.get(sec_name, 0.45)
            for sent in split_sentences(sec_text):
                # Track explicit resolution claims for temporal superseding checks
                if sec_name not in ("limitations", "future_work") and _RESOLUTION_CLAIM_RE.search(sent):
                    if not _SELF_UNRESOLVED_RE.search(sent):
                        toks = set(tokenize_content(sent))
                        if len(toks) >= 3:
                            resolution_claims.append(
                                _ResolutionClaim(paper=paper, section=sec_name, sentence=sent, tokens=toks)
                            )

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

    extra_facets = profile.facet_keywords if profile else None
    results: list[GapItem] = []
    for cat in ("explicit_limitation", "future_work", "open_problem"):
        clustered = _cluster_candidates(
            by_category[cat],
            category=cat,
            resolutions=resolution_claims,
            extra_facets=extra_facets,
        )
        results.extend(clustered[:max_per_category])
    return results
