"""Zero-API-key multi-source literature overlap and gap-status auditor (`rgf novelty`).

Evaluates candidate research ideas (`[Concept Group 1] x [Group 2] x ...`) across:
1. Local and cached workspace topic corpora (`topics/<slug>/`)
2. Live targeted searches across OpenAlex, Crossref, and arXiv.

Design principles (v0.3.0):
- NEVER outputs an arbitrary numeric "novelty score" (e.g. 97/100) or claims
  "100% novel" / "collision-free" / "guaranteed Q1".
- Separates: Novelty (overlap signal), Importance, Feasibility, and Evidence Confidence.
- Classifies each candidate strictly into one of four evidence-grounded statuses:
  `Already addressed` | `Partially addressed` | `Potentially open` | `Unverified`.
- Distinguishes terms actively USED in a paper from background/intro/reference MENTIONS.
- Clearly separates confirmed search facts from interpretations and limitations.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
from typing import Any

from ..models import (
    NoveltyAuditReport,
    NoveltyCandidateAudit,
    NoveltyMatch,
    Paper,
)
from ..profiles import ResearchProfile
from ..sources import DEFAULT_SOURCES, fetch_from_sources_detailed
from ..sources.base import deduplicate_papers
from .coverage_matrix import classify_pattern_in_paper, parse_custom_taxonomy_entry
from .text_utils import split_sentences, truncate_quote

_STATUS_SORT_ORDER = {
    "Potentially open": 4,
    "Partially addressed": 3,
    "Unverified": 2,
    "Already addressed": 1,
}

_CONF_SORT_ORDER = {"high": 3, "medium": 2, "low": 1}


def _build_targeted_queries(
    parsed_groups: list[tuple[str, list[Any], list[str]]],
    extra_queries: list[str] | None = None,
    max_auto_queries: int = 4,
) -> list[str]:
    """Build compact, high-recall API search queries combining primary and synonym aliases."""
    queries: list[str] = []
    if extra_queries:
        for q in extra_queries:
            if q and q.strip() and q.strip() not in queries:
                queries.append(q.strip())

    anchor_terms = [aliases[0] for _, _, aliases in parsed_groups if aliases]
    if anchor_terms:
        full_q = " ".join(anchor_terms)
        if full_q not in queries:
            queries.append(full_q)

    budget = max(max_auto_queries, len(extra_queries or []) + 1)
    if len(parsed_groups) >= 2 and len(queries) < budget:
        for idx, (_, _, aliases) in enumerate(parsed_groups):
            for alt in aliases[1:3]:
                combo = [
                    alt if j == idx else (parsed_groups[j][2][0] if parsed_groups[j][2] else "")
                    for j in range(len(parsed_groups))
                ]
                q_str = " ".join(c for c in combo if c).strip()
                if q_str and q_str not in queries:
                    queries.append(q_str)
                if len(queries) >= budget:
                    return queries

    if len(parsed_groups) >= 3 and len(queries) < budget:
        for g1, g2 in combinations(parsed_groups, 2):
            if g1[2] and g2[2]:
                pair_q = f"{g1[2][0]} {g2[2][0]}"
                if pair_q not in queries:
                    queries.append(pair_q)
                if len(queries) >= budget:
                    break

    return queries


def _extract_what_they_did(paper: Paper) -> str:
    """Extract a concise factual snippet describing what the paper actually did."""
    for source_text in (
        paper.sections.get("abstract") or paper.abstract,
        paper.sections.get("methodology", ""),
        paper.sections.get("results", ""),
        paper.sections.get("conclusion", ""),
    ):
        if not source_text:
            continue
        sents = split_sentences(source_text)
        if sents:
            # Prefer a sentence describing the study's own action
            for s in sents[:4]:
                low = s.lower()
                if any(cue in low for cue in ("we ", "this study", "this paper", "our ", "herein", "propose", "simulate", "investigate", "develop")):
                    return truncate_quote(s, 220)
            return truncate_quote(sents[0], 220)
        return truncate_quote(source_text, 220)
    return f"Title-only metadata record (no abstract/full text retrieved from {paper.source})."


def _assess_evidence_confidence(
    total_checked: int,
    full_text_checked: int,
    sources_succeeded: list[str],
    sources_failed: dict[str, str],
    live_fetch: bool,
    direct_count: int,
) -> tuple[str, str]:
    """Assess evidence confidence independently of novelty."""
    reasons: list[str] = []
    if direct_count >= 3:
        # Proving a topic IS already addressed requires far fewer total records than proving absence
        conf = "high" if full_text_checked >= 1 or len(sources_succeeded) >= 2 else "medium"
        reasons.append(f"{direct_count} direct multi-axis overlap paper(s) retrieved.")
        if full_text_checked == 0:
            reasons.append("Matched records are abstract/metadata-only; read full papers to verify exact overlap.")
        return conf, " ".join(reasons)

    if live_fetch and not sources_succeeded:
        return "low", "All live API sources failed; conclusions rest solely on local cache."
    if total_checked < 15:
        return "low", f"Only {total_checked} deduplicated record(s) checked; sample is too small to judge absence."

    if sources_failed:
        reasons.append(f"Partial API coverage ({', '.join(sources_failed)} failed).")
    if full_text_checked == 0:
        reasons.append(f"All {total_checked} checked records are abstract/metadata-only (no full-text PDFs inspected).")
    else:
        reasons.append(f"{full_text_checked}/{total_checked} checked records include parsed full text.")

    if total_checked >= 50 and full_text_checked >= 5 and not sources_failed and (not live_fetch or len(sources_succeeded) >= 2):
        return "high", f"Broad multi-source pool ({total_checked} papers). " + " ".join(reasons)
    if total_checked >= 25 and (full_text_checked >= 2 or len(sources_succeeded) >= 2):
        return "medium", f"Moderate pool ({total_checked} papers). " + " ".join(reasons)
    return "low", f"Limited pool ({total_checked} papers). " + " ".join(reasons)


def _classify_candidate_status(
    direct_cnt: int,
    near_cnt: int,
    mention_only_cnt: int,
    total_checked: int,
    evidence_confidence: str,
    sources_failed: dict[str, str],
    live_fetch: bool,
) -> tuple[str, str]:
    """Classify into strict 4-tier status + plain-English novelty overlap assessment."""
    if direct_cnt >= 3:
        return (
            "Already addressed",
            f"Direct overlap found in {direct_cnt} paper(s) matching all required concept axes "
            f"(plus {near_cnt} partial overlap(s)). Core combination appears well-established.",
        )
    if direct_cnt in (1, 2):
        return (
            "Partially addressed",
            f"Found {direct_cnt} direct overlap paper(s) matching all required axes and {near_cnt} close partial "
            "overlap(s). Inspect those exact papers to determine what narrower sub-problem remains open.",
        )

    # Zero direct overlaps found: guard rigorously against claiming novelty on weak evidence!
    if total_checked < 20 or (live_fetch and sources_failed and len(sources_failed) >= 2):
        return (
            "Unverified",
            f"0 direct overlaps detected across only {total_checked} checked record(s)"
            + (f" ({mention_only_cnt} background-mention-only hit(s) excluded)" if mention_only_cnt else "")
            + ". Evidence base is too limited/incomplete to classify this gap as open.",
        )

    if evidence_confidence == "low" and near_cnt == 0:
        return (
            "Unverified",
            f"0 direct overlaps and 0 close partial neighbors in {total_checked} checked records. "
            "Zero neighbors may indicate overly narrow keywords, mismatched terminology, or an unverified niche.",
        )

    if near_cnt >= 5:
        return (
            "Partially addressed",
            f"0 exact N/N active-usage collisions in {total_checked} records "
            + (f"({mention_only_cnt} background-mention-only hit(s) excluded), " if mention_only_cnt else "")
            + f"but {near_cnt} close partial neighbor(s) cover (N-1)/N axes. Carefully verify whether remaining distinction is scientifically substantial.",
        )

    return (
        "Potentially open",
        f"0 direct active-usage overlaps detected across {total_checked} deduplicated records "
        + (f"({mention_only_cnt} background-mention-only hit(s) excluded; " if mention_only_cnt else "(")
        + f"{near_cnt} partial overlap(s) covering N-1/N axes). Absence in checked sources is encouraging but NOT proof of global novelty.",
    )


def audit_single_candidate(
    candidate_id: str,
    title: str,
    raw_groups: list[str],
    base_papers: list[Paper],
    live_fetch: bool = True,
    sources: list[str] | None = None,
    limit_per_query: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    doc_types: list[str] | None = None,
    extra_queries: list[str] | None = None,
    profile: ResearchProfile | None = None,
    research_question: str = "",
    importance_note: str = "",
    feasibility_note: str = "",
    how_proposed_differs: str = "",
) -> tuple[NoveltyCandidateAudit, list[Paper], list[str]]:
    """Audit a single candidate research topic for direct overlaps, mention-only hits, and partial overlaps."""
    profile_syns = profile.synonym_groups if profile else None
    parsed_groups = []
    for raw in raw_groups:
        lbl, pats, aliases = parse_custom_taxonomy_entry(raw, profile_synonyms=profile_syns)
        if lbl and pats:
            parsed_groups.append((lbl, pats, aliases))

    if len(parsed_groups) < 2:
        raise ValueError(f"Candidate '{title}' requires at least 2 concept groups for overlap auditing.")

    warnings: list[str] = []
    fetched_live: list[Paper] = []
    queries_run: list[str] = []
    active_sources = sources or list(DEFAULT_SOURCES)
    sources_succeeded_set: set[str] = set()
    sources_failed: dict[str, str] = {}

    if live_fetch:
        queries_run = _build_targeted_queries(parsed_groups, extra_queries=extra_queries)
        for q in queries_run:
            papers_q, run_rec = fetch_from_sources_detailed(
                query=q,
                sources=active_sources,
                limit_per_source=limit_per_query,
                year_from=year_from,
                year_to=year_to,
                doc_types=doc_types,
            )
            fetched_live.extend(papers_q)
            warnings.extend(run_rec.warnings)
            sources_succeeded_set.update(run_rec.sources_succeeded)
            for s_name, err_msg in run_rec.sources_failed.items():
                if s_name not in sources_succeeded_set:
                    sources_failed[s_name] = err_msg

    # Clear failure entry if source succeeded on at least one query
    for s_ok in sources_succeeded_set:
        sources_failed.pop(s_ok, None)

    pool = deduplicate_papers(list(base_papers) + fetched_live)
    if year_from is not None:
        pool = [p for p in pool if p.year is None or p.year >= year_from]
    if year_to is not None:
        pool = [p for p in pool if p.year is None or p.year <= year_to]
    if doc_types:
        allowed_dt = {d.strip().lower() for d in doc_types if d.strip()}
        pool = [p for p in pool if not p.doc_type or p.doc_type.lower() in allowed_dt]

    group_labels = [lbl for lbl, _, _ in parsed_groups]
    group_counts: dict[str, int] = {lbl: 0 for lbl in group_labels}
    mention_only_group_counts: dict[str, int] = {lbl: 0 for lbl in group_labels}
    direct_overlaps: list[NoveltyMatch] = []
    mention_only_matches: list[NoveltyMatch] = []
    partial_overlaps: list[NoveltyMatch] = []
    venue_counter: Counter[str] = Counter()
    n_groups = len(parsed_groups)

    full_text_checked = sum(1 for p in pool if p.has_full_text)
    abstract_only_checked = len(pool) - full_text_checked

    for paper in pool:
        used_groups: list[str] = []
        mention_groups: list[str] = []
        missing_groups: list[str] = []

        for lbl, pats, _ in parsed_groups:
            role, _ = classify_pattern_in_paper(paper, pats)
            if role == "used":
                used_groups.append(lbl)
                group_counts[lbl] += 1
            elif role == "mentioned_only":
                mention_groups.append(lbl)
                mention_only_group_counts[lbl] += 1
            else:
                missing_groups.append(lbl)

        ev_basis = "full_text" if paper.has_full_text else "abstract_only"
        any_matched = used_groups + mention_groups

        if len(used_groups) == n_groups:
            if paper.venue:
                venue_counter[paper.venue] += 1
            direct_overlaps.append(
                NoveltyMatch(
                    paper_id=paper.paper_id,
                    title=paper.title,
                    authors=list(paper.authors[:5]),
                    citation=paper.short_citation(),
                    year=paper.year,
                    venue=paper.venue,
                    doi=paper.doi,
                    url=paper.resolved_url(),
                    evidence_basis=ev_basis,
                    match_type="used",
                    matched_groups=used_groups,
                    mention_only_groups=[],
                    missing_groups=[],
                    what_they_did=_extract_what_they_did(paper),
                )
            )
        elif len(any_matched) == n_groups and mention_groups:
            # All axes appear somewhere in the paper, but >=1 axis is ONLY mentioned in background/intro!
            mention_only_matches.append(
                NoveltyMatch(
                    paper_id=paper.paper_id,
                    title=paper.title,
                    authors=list(paper.authors[:5]),
                    citation=paper.short_citation(),
                    year=paper.year,
                    venue=paper.venue,
                    doi=paper.doi,
                    url=paper.resolved_url(),
                    evidence_basis=ev_basis,
                    match_type="mentioned_only",
                    matched_groups=used_groups,
                    mention_only_groups=mention_groups,
                    missing_groups=[],
                    what_they_did=_extract_what_they_did(paper),
                )
            )
        elif len(used_groups) == n_groups - 1 and n_groups >= 2:
            if paper.venue:
                venue_counter[paper.venue] += 1
            partial_overlaps.append(
                NoveltyMatch(
                    paper_id=paper.paper_id,
                    title=paper.title,
                    authors=list(paper.authors[:5]),
                    citation=paper.short_citation(),
                    year=paper.year,
                    venue=paper.venue,
                    doi=paper.doi,
                    url=paper.resolved_url(),
                    evidence_basis=ev_basis,
                    match_type="used",
                    matched_groups=used_groups,
                    mention_only_groups=mention_groups,
                    missing_groups=[g for g in group_labels if g not in used_groups],
                    what_they_did=_extract_what_they_did(paper),
                )
            )

    direct_overlaps.sort(key=lambda m: (m.year or 0), reverse=True)
    mention_only_matches.sort(key=lambda m: (m.year or 0), reverse=True)
    partial_overlaps.sort(key=lambda m: (m.year or 0), reverse=True)

    sources_ok_sorted = sorted(sources_succeeded_set) if live_fetch else ["local_cache"]
    ev_conf, ev_conf_reason = _assess_evidence_confidence(
        total_checked=len(pool),
        full_text_checked=full_text_checked,
        sources_succeeded=sources_ok_sorted,
        sources_failed=sources_failed,
        live_fetch=live_fetch,
        direct_count=len(direct_overlaps),
    )
    status, novelty_text = _classify_candidate_status(
        direct_cnt=len(direct_overlaps),
        near_cnt=len(partial_overlaps),
        mention_only_cnt=len(mention_only_matches),
        total_checked=len(pool),
        evidence_confidence=ev_conf,
        sources_failed=sources_failed,
        live_fetch=live_fetch,
    )

    # Strictly separate Confirmed Facts from Interpretations & Limitations
    confirmed_facts: list[str] = [
        f"Checked {len(pool)} deduplicated records ({full_text_checked} full-text, {abstract_only_checked} abstract/metadata-only).",
        f"Direct N/N active-usage matches: {len(direct_overlaps)}; background-mention-only matches: {len(mention_only_matches)}; (N-1)/N partial overlaps: {len(partial_overlaps)}.",
        "Per-axis active-usage counts: " + ", ".join(f"{g}={group_counts[g]}" for g in group_labels) + ".",
    ]
    if sources_failed:
        confirmed_facts.append("Unavailable/failed sources during run: " + ", ".join(f"{k} ({v})" for k, v in sources_failed.items()))

    interpretations_and_limits: list[str] = [
        "Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.",
    ]
    if abstract_only_checked > full_text_checked:
        interpretations_and_limits.append(
            f"Most checked records ({abstract_only_checked}/{len(pool)}) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear."
        )
    if mention_only_matches:
        interpretations_and_limits.append(
            f"{len(mention_only_matches)} paper(s) matched all axes only via background/introduction mentions and were separated from direct collisions; manually verify them if unsure."
        )
    if partial_overlaps:
        missing_counter = Counter(m.missing_groups[0] for m in partial_overlaps if len(m.missing_groups) == 1)
        if missing_counter:
            top_missing, cnt = missing_counter.most_common(1)[0]
            interpretations_and_limits.append(
                f"Most frequent missing element among closest neighbors is '{top_missing}' ({cnt}/{len(partial_overlaps)} partial overlaps)."
            )

    default_rq = research_question.strip() or (
        f"What unresolved scientific question requires combining {' + '.join(group_labels)} rather than existing partial approaches?"
    )
    unanswered: list[str] = []
    if partial_overlaps:
        unanswered.append(
            f"Verify from full texts of the top {min(5, len(partial_overlaps))} partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts."
        )
    if direct_overlaps:
        unanswered.append(
            f"Inspect the {len(direct_overlaps)} direct-overlap paper(s) to check whether your proposed scope differs substantively or duplicates existing results."
        )
    if not unanswered:
        unanswered.append("Check broader synonyms and independent manual web/scholar searches before concluding the problem is open.")

    audit = NoveltyCandidateAudit(
        candidate_id=candidate_id,
        title=title,
        groups=group_labels,
        total_papers_checked=len(pool),
        full_text_checked=full_text_checked,
        abstract_only_checked=abstract_only_checked,
        research_question=default_rq,
        group_counts=group_counts,
        mention_only_group_counts=mention_only_group_counts,
        exact_collision_count=len(direct_overlaps),
        mention_only_collision_count=len(mention_only_matches),
        near_neighbor_count=len(partial_overlaps),
        status=status,
        novelty_assessment=novelty_text,
        importance_assessment=importance_note.strip() or "Unassessed automatically (requires domain researcher judgment)",
        feasibility_assessment=feasibility_note.strip() or "Unassessed automatically (requires tool, parameter, and data verification)",
        evidence_confidence=ev_conf,
        evidence_confidence_reason=ev_conf_reason,
        direct_overlaps=direct_overlaps[:15],
        mention_only_matches=mention_only_matches[:10],
        partial_overlaps=partial_overlaps[:15],
        neighbor_venues=dict(venue_counter.most_common(10)),
        queries_executed=queries_run,
        sources_succeeded=sources_ok_sorted,
        sources_failed=sources_failed,
        confirmed_facts=confirmed_facts,
        interpretations_and_limits=interpretations_and_limits,
        how_proposed_differs=how_proposed_differs.strip() or "Requires manual comparison against closest partial/direct overlaps listed below.",
        unanswered_questions=unanswered,
    )
    return audit, fetched_live, warnings


def audit_candidates_novelty(
    candidates_spec: list[dict[str, Any]],
    base_papers: list[Paper] | None = None,
    topics_included: list[str] | None = None,
    live_fetch: bool = True,
    sources: list[str] | None = None,
    limit_per_query: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    doc_types: list[str] | None = None,
    profile: ResearchProfile | None = None,
) -> NoveltyAuditReport:
    """Run evidence-grounded overlap and status auditing across one or more candidate specs."""
    active_sources = sources if live_fetch and sources else (list(DEFAULT_SOURCES) if live_fetch else ["local_cache"])
    rolling_pool = deduplicate_papers(list(base_papers or []))
    audits: list[NoveltyCandidateAudit] = []
    all_warnings: list[str] = []

    for idx, spec in enumerate(candidates_spec, start=1):
        cid = str(spec.get("id") or f"CAND-{idx:02d}")
        title = str(spec.get("title") or f"Candidate {idx}").strip()
        groups = list(spec.get("groups") or [])
        extra_queries = list(spec.get("queries") or [])

        audit, newly_fetched, warnings = audit_single_candidate(
            candidate_id=cid,
            title=title,
            raw_groups=groups,
            base_papers=rolling_pool,
            live_fetch=live_fetch,
            sources=sources,
            limit_per_query=limit_per_query,
            year_from=spec.get("year_from", year_from),
            year_to=spec.get("year_to", year_to),
            doc_types=spec.get("doc_types", doc_types),
            extra_queries=extra_queries,
            profile=profile,
            research_question=str(spec.get("research_question") or ""),
            importance_note=str(spec.get("importance") or ""),
            feasibility_note=str(spec.get("feasibility") or ""),
            how_proposed_differs=str(spec.get("how_proposed_differs") or ""),
        )
        audits.append(audit)
        all_warnings.extend(warnings)
        if newly_fetched:
            rolling_pool = deduplicate_papers(rolling_pool + newly_fetched)

    audits.sort(
        key=lambda a: (
            _STATUS_SORT_ORDER.get(a.status, 0),
            _CONF_SORT_ORDER.get(a.evidence_confidence, 0),
            -a.exact_collision_count,
        ),
        reverse=True,
    )

    return NoveltyAuditReport(
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        sources_used=active_sources,
        topics_included=list(topics_included or []),
        candidates=audits,
        warnings=all_warnings,
        filters_applied={
            "year_from": year_from,
            "year_to": year_to,
            "doc_types": list(doc_types or []),
            "limit_per_query": limit_per_query,
            "live_fetch": live_fetch,
        },
        profile_used=profile.name if profile else None,
    )
