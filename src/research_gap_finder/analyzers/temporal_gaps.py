"""Temporal, stagnation, and emerging-frontier research gap analyzer."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ..models import EvidenceQuote, GapItem, Paper
from .text_utils import tokenize_content


_BROAD_DISCIPLINES: frozenset[str] = frozenset(
    {
        "artificial intelligence", "computer science", "machine learning", "natural language processing",
        "medicine", "psychology", "biology", "chemistry", "physics", "mathematics", "engineering",
        "economics", "sociology", "philosophy", "history", "geography", "political science",
        "business", "art", "geology", "materials science", "environmental science", "law",
        "education", "data science", "information retrieval", "deep learning", "software engineering",
        "cs.cl", "cs.ai", "cs.lg", "cs.cv", "cs.ir", "cs.hc", "cs.se", "stat.ml",
    }
)


def _paper_themes(paper: Paper) -> set[str]:
    """Extract specific normalized concepts/themes for temporal tracking (excluding broad disciplines)."""
    themes: set[str] = set()
    for concept in paper.concepts:
        cleaned = concept.strip()
        if cleaned and len(cleaned) >= 4 and cleaned.lower() not in _BROAD_DISCIPLINES:
            themes.add(cleaned)
    # Fallback to title bigrams if paper has no specific API-assigned concepts
    if not themes:
        toks = tokenize_content(paper.title)
        for i in range(len(toks) - 1):
            bigram = f"{toks[i]} {toks[i + 1]}"
            if bigram not in _BROAD_DISCIPLINES:
                themes.add(bigram)
    return themes


def analyze_temporal_gaps(papers: list[Paper], max_gaps: int = 8) -> tuple[dict[str, Any], list[GapItem]]:
    """Detect stalled sub-topics, nascent under-explored frontiers, and aging citation anchors."""
    dated = [p for p in papers if p.year is not None]
    if len(dated) < 4:
        return {"dated_papers": len(dated), "by_year": {}}, []

    year_counts = Counter(p.year for p in dated if p.year is not None)
    min_year = min(year_counts)
    max_year = max(year_counts)
    span = max_year - min_year

    theme_papers: dict[str, list[Paper]] = defaultdict(list)
    for paper in dated:
        for theme in _paper_themes(paper):
            theme_papers[theme].append(paper)

    gaps: list[GapItem] = []

    # 1. Stalled / Unrevisited Sub-Topics (appeared >= 2 times historically, 0 times in recent 2 years)
    if span >= 3:
        recent_cutoff = max_year - 1  # last 2 calendar years of corpus
        stalled: list[tuple[float, str, list[Paper]]] = []
        for theme, plist in theme_papers.items():
            if len(plist) < 2:
                continue
            latest = max(p.year for p in plist if p.year is not None)
            if latest < recent_cutoff:
                total_cites = sum(p.citations or 0 for p in plist)
                gap_years = max_year - latest
                score = min(84.0, 44.0 + len(plist) * 6.0 + min(gap_years, 5) * 4.5 + (8.0 if total_cites >= 50 else 0.0))
                stalled.append((score, theme, plist))

        stalled.sort(key=lambda item: item[0], reverse=True)
        for score, theme, plist in stalled[:3]:
            years = sorted({p.year for p in plist if p.year is not None})
            latest = years[-1]
            cites = sum(p.citations or 0 for p in plist)
            evidence = [
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="temporal:stalled",
                    quote=f"Theme '{theme}' last appeared in {p.year} (citations: {p.citations if p.citations is not None else 'n/a'}).",
                    source=p.source,
                    url=p.url,
                )
                for p in sorted(plist, key=lambda x: x.citations or 0, reverse=True)[:3]
            ]
            gaps.append(
                GapItem(
                    gap_id="",
                    category="temporal_gap",
                    title=f"Stalled sub-theme: '{theme}' (no papers since {latest})",
                    summary=(
                        f"'{theme}' appeared in {len(plist)} papers ({years[0]}-{latest}, {cites} combined citations) "
                        f"but has 0 papers in the latest {max_year - latest} years ({latest + 1}-{max_year}) of this corpus."
                    ),
                    severity_score=round(score, 1),
                    confidence="medium" if len(plist) >= 3 else "low",
                    facet="Longitudinal & Temporal Validity",
                    paper_count=len(plist),
                    years_spanned=years,
                    evidence=evidence,
                    suggested_questions=[
                        f"Why did work on '{theme}' stall after {latest}, and do newer methods resolve the bottlenecks that previously limited it?"
                    ],
                    verification_steps=[
                        f"Search {latest + 1}-{max_year} specifically for '{theme}' to distinguish genuine abandonment from a terminology shift.",
                    ],
                    metadata={"subtype": "stalled_theme", "theme": theme, "last_year": latest, "citations": cites},
                )
            )

    # 2. Emerging / Thinly Explored Frontier Themes (appeared only in latest 2 years with small count)
    if span >= 2:
        recent_cutoff = max_year - 1
        emerging: list[tuple[float, str, list[Paper]]] = []
        for theme, plist in theme_papers.items():
            years = [p.year for p in plist if p.year is not None]
            if not years:
                continue
            earliest = min(years)
            if earliest >= recent_cutoff and 1 <= len(plist) <= 2:
                # Prefer multi-word specific themes over single generic concepts
                specificity = 8.0 if " " in theme else 0.0
                score = min(78.0, 50.0 + len(plist) * 8.0 + specificity)
                emerging.append((score, theme, plist))

        emerging.sort(key=lambda item: (item[0], len(item[2])), reverse=True)
        for score, theme, plist in emerging[:3]:
            years = sorted({p.year for p in plist if p.year is not None})
            evidence = [
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="temporal:emerging",
                    quote=f"Nascent theme '{theme}' appears only in recent work ({p.year}).",
                    source=p.source,
                    url=p.url,
                )
                for p in plist[:2]
            ]
            gaps.append(
                GapItem(
                    gap_id="",
                    category="temporal_gap",
                    title=f"Emerging under-explored frontier: '{theme}' ({len(plist)} recent paper(s))",
                    summary=(
                        f"'{theme}' emerged only in {years[0]}-{years[-1]} with just {len(plist)} paper(s) in this corpus, "
                        "indicating an early-stage frontier lacking thorough benchmarking and replication."
                    ),
                    severity_score=round(score, 1),
                    confidence="low" if len(plist) == 1 else "medium",
                    facet="Emerging Frontier",
                    paper_count=len(plist),
                    years_spanned=years,
                    evidence=evidence,
                    suggested_questions=[
                        f"What systematic benchmarks, failure analyses, or replications are needed to validate early findings on '{theme}'?"
                    ],
                    verification_steps=[
                        f"Check arXiv preprints from {max_year} for '{theme}' to see how fast the frontier is filling.",
                    ],
                    metadata={"subtype": "emerging_frontier", "theme": theme},
                )
            )

    # 3. Aging Anchor Gap: top-cited papers are >= 4 years older than corpus max_year
    cited_papers = [p for p in dated if p.citations is not None and p.citations >= 50]
    if cited_papers and span >= 4:
        top_cited = sorted(cited_papers, key=lambda p: p.citations or 0, reverse=True)[:3]
        avg_top_age = sum(max_year - (p.year or max_year) for p in top_cited) / len(top_cited)
        if avg_top_age >= 4.0:
            evidence = [
                EvidenceQuote(
                    paper_id=p.paper_id,
                    paper_title=p.title,
                    citation=p.short_citation(),
                    year=p.year,
                    section="temporal:anchor",
                    quote=f"High-citation anchor ({p.citations} citations, published {p.year}).",
                    source=p.source,
                    url=p.url,
                )
                for p in top_cited
            ]
            gaps.append(
                GapItem(
                    gap_id="",
                    category="temporal_gap",
                    title=f"Outdated foundational anchors (top-cited works average {avg_top_age:.1f} years old)",
                    summary=(
                        f"The 3 highest-cited works in this corpus average {avg_top_age:.1f} years behind the latest "
                        f"literature ({max_year}), signaling potential value in modern replication or baseline re-evaluation."
                    ),
                    severity_score=64.0,
                    confidence="medium",
                    facet="Longitudinal & Temporal Validity",
                    paper_count=len(top_cited),
                    years_spanned=sorted({p.year for p in top_cited if p.year is not None}),
                    evidence=evidence,
                    suggested_questions=[
                        "Do the empirical conclusions of the dominant older foundational papers still hold under contemporary datasets, scales, and baselines?"
                    ],
                    verification_steps=[
                        "Check recent citing papers to verify whether a modern replication study already re-evaluated these anchors.",
                    ],
                    metadata={"subtype": "aging_anchors", "avg_age_years": round(avg_top_age, 1)},
                )
            )

    gaps.sort(key=lambda g: g.severity_score, reverse=True)
    profile = {
        "dated_papers": len(dated),
        "year_min": min_year,
        "year_max": max_year,
        "by_year": {str(y): year_counts[y] for y in sorted(year_counts)},
    }
    return profile, gaps[:max_gaps]
