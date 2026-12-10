"""Command-line interface for research-gap-finder (`rgf`)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import __version__
from .analyzers import audit_candidates_novelty, compare_topic_reports, run_gap_pipeline
from .models import Paper
from .parsers import extract_pdf_text, pdf_backend_info, split_academic_sections
from .parsers.sections import clean_extracted_text
from .profiles import ResearchProfile, list_available_profiles, load_profile
from .reporting import (
    load_gap_report_json,
    render_cross_topic_markdown,
    render_gap_report_markdown,
    render_novelty_audit_markdown,
    save_cross_topic_json,
    save_gap_report_json,
    save_novelty_audit_json,
)
from .sources import (
    DEFAULT_SOURCES,
    SOURCE_REGISTRY,
    SourceFetchError,
    download_pdf,
    fetch_arxiv_id,
    fetch_by_doi,
    fetch_from_sources_detailed,
)
from .sources.base import deduplicate_papers, http_get_bytes
from .workspace import Workspace, slugify_topic


def _parse_csv(raw: str | None) -> list[str]:
    if not raw:
        return []
    sep = ";" if ";" in raw else ","
    return [item.strip() for item in raw.split(sep) if item.strip()]


def _normalize_queries_arg(raw_q: list[str] | str | None) -> list[str]:
    if not raw_q:
        return []
    if isinstance(raw_q, str):
        return [raw_q.strip()] if raw_q.strip() else []
    return [q.strip() for q in raw_q if q and q.strip()]


def _resolve_optional_profile(profile_ref: str | None, ws: Workspace) -> ResearchProfile | None:
    if not profile_ref:
        return None
    return load_profile(profile_ref, workspace_root=ws.root)


def _enrich_with_downloaded_pdfs(
    ws: Workspace,
    slug: str,
    papers: list[Paper],
    max_pdfs: int,
) -> tuple[int, list[str]]:
    """Optionally download open-access PDFs and extract full text + academic sections."""
    if max_pdfs <= 0:
        return 0, []

    downloaded = 0
    warnings: list[str] = []
    dest_dir = ws.downloaded_pdfs_dir(slug)

    for paper in papers:
        if downloaded >= max_pdfs:
            break
        if paper.has_full_text or not paper.pdf_url:
            continue
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", paper.paper_id) + ".pdf"
        dest = dest_dir / safe_name
        try:
            if not dest.exists():
                download_pdf(paper.pdf_url, dest)
            raw_text = extract_pdf_text(dest)
            cleaned = clean_extracted_text(raw_text)
            if cleaned:
                paper.full_text = cleaned
                paper.sections = split_academic_sections(cleaned, abstract=paper.abstract)
                paper.has_full_text = True
                paper.local_path = str(dest)
                downloaded += 1
        except Exception as exc:
            warnings.append(f"PDF enrichment skipped for {paper.paper_id}: {exc}")
    return downloaded, warnings


def cmd_init(args: argparse.Namespace, ws: Workspace) -> int:
    queries = _normalize_queries_arg(args.query) or None
    sources = _parse_csv(args.sources) or None
    doc_types = _parse_csv(args.doc_types) or None
    if args.profile:
        try:
            _resolve_optional_profile(args.profile, ws)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1

    config = ws.init_topic(
        slug_or_name=args.topic,
        name=args.name,
        description=args.description or "",
        queries=queries,
        sources=sources,
        year_from=args.year_from,
        year_to=args.year_to,
        doc_types=doc_types,
        profile=args.profile,
        custom_methods=_parse_csv(args.methods),
        custom_contexts=_parse_csv(args.contexts),
    )
    print(f"Initialized topic '{config.slug}' at {ws.topic_dir(config.slug)}")
    if config.profile:
        print(f"  - Active optional profile: {config.profile}")
    print(f"  - Drop local PDFs/notes in: {ws.papers_dir(config.slug)}")
    print(f"  - Edit custom methods/contexts in: {ws.topic_config_path(config.slug)}")
    print(f"  - Run: rgf scan {config.slug}")
    return 0


def cmd_fetch(args: argparse.Namespace, ws: Workspace) -> int:
    slug = slugify_topic(args.topic)
    cli_queries = _normalize_queries_arg(args.query)
    if not ws.topic_config_path(slug).exists():
        config = ws.init_topic(slug, queries=cli_queries or None)
    else:
        config = ws.load_topic_config(slug)

    queries = cli_queries if cli_queries else (config.queries or [config.name])
    sources = _parse_csv(args.sources) or config.sources or DEFAULT_SOURCES
    year_from = args.year_from if args.year_from is not None else config.year_from
    year_to = args.year_to if args.year_to is not None else config.year_to
    doc_types = _parse_csv(getattr(args, "doc_types", None)) or config.doc_types or None
    exclude_terms = _parse_csv(getattr(args, "exclude", None)) or config.exclude_terms or None

    fetched_all: list[Paper] = []
    all_warnings: list[str] = []
    search_records: list[dict] = []

    for q in queries:
        print(f"Fetching papers for '{slug}' | query='{q}' | sources={','.join(sources)} ...")
        papers, run_rec = fetch_from_sources_detailed(
            query=q,
            sources=sources,
            limit_per_source=args.limit,
            year_from=year_from,
            year_to=year_to,
            doc_types=doc_types,
            exclude_terms=exclude_terms,
        )
        fetched_all.extend(papers)
        all_warnings.extend(run_rec.warnings)
        search_records.append(run_rec.to_dict())

    merged = ws.save_fetched_papers(slug, fetched_all, merge=not args.replace)
    ws.append_search_log(slug, search_records, replace=args.replace)

    if args.download_pdfs > 0:
        dl_count, dl_warnings = _enrich_with_downloaded_pdfs(ws, slug, merged, max_pdfs=args.download_pdfs)
        all_warnings.extend(dl_warnings)
        if dl_count > 0:
            ws.save_fetched_papers(slug, merged, merge=False)
            print(f"Enriched {dl_count} paper(s) with full-text open-access PDFs.")

    ft_total = sum(1 for p in merged if p.has_full_text)
    print(
        f"Stored {len(merged)} unique fetched paper(s) ({ft_total} full-text, {len(merged) - ft_total} abstract-only) "
        f"in {ws.fetched_papers_path(slug)}"
    )
    print(f"Logged {len(search_records)} search run(s) to {ws.search_log_path(slug)}")
    for w in all_warnings:
        print(f"  [warning] {w}", file=sys.stderr)
    return 0


def cmd_add(args: argparse.Namespace, ws: Workspace) -> int:
    slug = slugify_topic(args.topic)
    if not ws.topic_config_path(slug).exists():
        ws.init_topic(slug)

    added: list[Paper] = []
    warnings: list[str] = []

    for doi in args.doi or []:
        try:
            paper = fetch_by_doi(doi)
            if paper:
                added.append(paper)
                print(f"Resolved DOI {doi}: {paper.title} ({paper.year or 'n.d.'})")
            else:
                warnings.append(f"DOI not found: {doi}")
        except SourceFetchError as exc:
            warnings.append(f"DOI {doi}: {exc}")

    for arxiv_id in args.arxiv or []:
        try:
            paper = fetch_arxiv_id(arxiv_id)
            if paper:
                added.append(paper)
                print(f"Resolved arXiv {arxiv_id}: {paper.title} ({paper.year or 'n.d.'})")
            else:
                warnings.append(f"arXiv ID not found: {arxiv_id}")
        except SourceFetchError as exc:
            warnings.append(f"arXiv {arxiv_id}: {exc}")

    if not added:
        for w in warnings:
            print(f"  [warning] {w}", file=sys.stderr)
        print("No papers were added.", file=sys.stderr)
        return 1

    if args.download_pdf:
        dl_count, dl_warnings = _enrich_with_downloaded_pdfs(ws, slug, added, max_pdfs=len(added))
        warnings.extend(dl_warnings)
        if dl_count:
            print(f"Downloaded & parsed full-text PDF for {dl_count} added paper(s).")

    merged = ws.save_fetched_papers(slug, added, merge=True)
    print(f"Topic '{slug}' now has {len(merged)} fetched paper(s).")
    for w in warnings:
        print(f"  [warning] {w}", file=sys.stderr)
    return 0


def cmd_ingest(args: argparse.Namespace, ws: Workspace) -> int:
    slug = slugify_topic(args.topic)
    if not ws.topic_config_path(slug).exists():
        ws.init_topic(slug)
    papers, warnings = ws.ingest_local_papers(slug)
    print(f"Ingested {len(papers)} local paper(s) from {ws.papers_dir(slug)}")
    for w in warnings:
        print(f"  [warning] {w}", file=sys.stderr)
    return 0


def cmd_analyze(args: argparse.Namespace, ws: Workspace) -> int:
    slug = slugify_topic(args.topic)
    config = ws.load_topic_config(slug)
    profile_ref = getattr(args, "profile", None) or config.profile
    try:
        profile = _resolve_optional_profile(profile_ref, ws)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    papers, warnings = ws.load_all_topic_papers(slug, auto_ingest_local=True)

    if not papers:
        print(
            f"No papers found for topic '{slug}'. Add files to {ws.papers_dir(slug)} or run `rgf fetch {slug}`.",
            file=sys.stderr,
        )
        return 1

    search_log = ws.load_search_log(slug)
    report = run_gap_pipeline(
        papers=papers,
        topic_slug=config.slug,
        topic_name=config.name,
        config=config,
        profile=profile,
        search_provenance=search_log,
    )

    md_path = ws.reports_dir(slug) / "gap-report.md"
    json_path = ws.reports_dir(slug) / "gap-report.json"
    md_path.write_text(render_gap_report_markdown(report), encoding="utf-8")
    save_gap_report_json(report, json_path)

    print(
        f"Analyzed {report.stats.total_papers} paper(s) "
        f"({report.stats.full_text_papers} full-text, {report.stats.abstract_only_papers} abstract-only) "
        f"-> surfaced {len(report.gaps)} candidate gap(s)."
    )
    if profile:
        print(f"  Optional profile: {profile.name}")
    print(f"  Markdown report:  {md_path}")
    print(f"  JSON report:      {json_path}")

    if report.gaps:
        print("\nTop 5 Candidate Gaps:")
        for gap in report.gaps[:5]:
            print(f"  [{gap.gap_id}] ({gap.status} | {gap.evidence_basis} | conf={gap.confidence}) {gap.title}")

    for w in warnings:
        print(f"  [warning] {w}", file=sys.stderr)
    return 0


def cmd_scan(args: argparse.Namespace, ws: Workspace) -> int:
    slug = slugify_topic(args.topic)
    cli_queries = _normalize_queries_arg(args.query)
    if args.profile:
        try:
            _resolve_optional_profile(args.profile, ws)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1

    if not ws.topic_config_path(slug).exists() or args.methods or args.contexts or args.name or args.profile or args.doc_types:
        ws.init_topic(
            slug_or_name=slug,
            name=args.name,
            queries=cli_queries or None,
            sources=_parse_csv(args.sources) or None,
            year_from=args.year_from,
            year_to=args.year_to,
            doc_types=_parse_csv(args.doc_types) or None,
            profile=args.profile,
            custom_methods=_parse_csv(args.methods),
            custom_contexts=_parse_csv(args.contexts),
        )

    if not args.offline:
        fetch_rc = cmd_fetch(args, ws)
        if fetch_rc != 0:
            return fetch_rc
    return cmd_analyze(args, ws)


def cmd_novelty(args: argparse.Namespace, ws: Workspace) -> int:
    try:
        profile = _resolve_optional_profile(args.profile, ws)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    candidates_spec: list[dict] = []
    if args.spec:
        spec_path = Path(args.spec)
        raw_spec = json.loads(spec_path.read_text(encoding="utf-8"))
        if isinstance(raw_spec, dict) and "candidates" in raw_spec:
            candidates_spec.extend(raw_spec["candidates"])
        elif isinstance(raw_spec, list):
            candidates_spec.extend(raw_spec)
        else:
            print("Invalid --spec JSON: expected a list of candidates or {'candidates': [...]}.", file=sys.stderr)
            return 1

    if args.group:
        if len(args.group) < 2:
            print("Provide at least two --group arguments when auditing a CLI candidate.", file=sys.stderr)
            return 1
        candidates_spec.append(
            {
                "id": "CLI-01",
                "title": args.title or "CLI Candidate Topic",
                "groups": list(args.group),
                "queries": _normalize_queries_arg(args.query),
            }
        )

    if not candidates_spec:
        print("Provide either `--spec candidates.json` or `--title \"...\" --group \"...\" --group \"...\"`.", file=sys.stderr)
        return 1

    topic_slugs: list[str] = []
    if args.all_topics:
        topic_slugs = [t["slug"] for t in ws.list_topics()]
    elif args.topic:
        topic_slugs = [slugify_topic(t) for t in args.topic]

    base_papers: list[Paper] = []
    warnings: list[str] = []
    for slug in topic_slugs:
        if ws.topic_config_path(slug).exists():
            tp, tw = ws.load_all_topic_papers(slug, auto_ingest_local=True)
            base_papers.extend(tp)
            warnings.extend(tw)
    base_papers = deduplicate_papers(base_papers)

    sources = _parse_csv(args.sources) or list(DEFAULT_SOURCES)
    doc_types = _parse_csv(args.doc_types) or None
    report = audit_candidates_novelty(
        candidates_spec=candidates_spec,
        base_papers=base_papers,
        topics_included=topic_slugs,
        live_fetch=not args.offline,
        sources=sources,
        limit_per_query=args.limit,
        year_from=args.year_from,
        year_to=args.year_to,
        doc_types=doc_types,
        profile=profile,
    )
    report.warnings = warnings + report.warnings

    ws.comparisons_dir.mkdir(parents=True, exist_ok=True)
    stem = args.output or "novelty-audit"
    md_path = ws.comparisons_dir / f"{stem}.md"
    json_path = ws.comparisons_dir / f"{stem}.json"

    md_path.write_text(render_novelty_audit_markdown(report), encoding="utf-8")
    save_novelty_audit_json(report, json_path)

    print(f"Audited {len(report.candidates)} candidate topic(s) -> saved evidence-grounded overlap report:")
    for cand in report.candidates:
        print(
            f"  [{cand.candidate_id}] {cand.status:<20} "
            f"(conf={cand.evidence_confidence:<6} | direct={cand.exact_collision_count} | "
            f"mention_only={cand.mention_only_collision_count} | partial={cand.near_neighbor_count}) "
            f"{cand.title}"
        )
    print(f"  Markdown report: {md_path}")
    print(f"  JSON report:     {json_path}")
    for w in report.warnings[:8]:
        print(f"  [warning] {w}", file=sys.stderr)
    return 0


def cmd_compare(args: argparse.Namespace, ws: Workspace) -> int:
    slugs = [slugify_topic(t) for t in args.topics]
    if len(slugs) < 2:
        print("Provide at least two topic slugs to compare.", file=sys.stderr)
        return 1

    reports = []
    for slug in slugs:
        report_json = ws.reports_dir(slug) / "gap-report.json"
        if report_json.exists() and not args.reanalyze:
            reports.append(load_gap_report_json(report_json))
        else:
            config = ws.load_topic_config(slug)
            profile = _resolve_optional_profile(config.profile, ws) if config.profile else None
            papers, _ = ws.load_all_topic_papers(slug, auto_ingest_local=True)
            if not papers:
                print(f"Topic '{slug}' has no papers to compare.", file=sys.stderr)
                return 1
            rep = run_gap_pipeline(
                papers,
                config.slug,
                config.name,
                config=config,
                profile=profile,
                search_provenance=ws.load_search_log(slug),
            )
            save_gap_report_json(rep, report_json)
            (ws.reports_dir(slug) / "gap-report.md").write_text(render_gap_report_markdown(rep), encoding="utf-8")
            reports.append(rep)

    cross_report = compare_topic_reports(reports)
    ws.comparisons_dir.mkdir(parents=True, exist_ok=True)
    stem = args.output or "__vs__".join(slugs)
    md_path = ws.comparisons_dir / f"{stem}.md"
    json_path = ws.comparisons_dir / f"{stem}.json"

    md_path.write_text(render_cross_topic_markdown(cross_report), encoding="utf-8")
    save_cross_topic_json(cross_report, json_path)

    print(f"Compared {', '.join(slugs)} -> surfaced {len(cross_report.gaps)} cross-topic bridge gap(s).")
    print(f"  Markdown report: {md_path}")
    print(f"  JSON report:     {json_path}")
    return 0


def cmd_list(args: argparse.Namespace, ws: Workspace) -> int:
    topics = ws.list_topics()
    if not topics:
        print("No topics initialized yet. Run `rgf init <topic-slug> --query \"...\"` or `rgf scan <topic-slug> --query \"...\"`.")
        return 0
    print(f"{'SLUG':<28} {'FETCHED':>7} {'LOCAL':>6} {'GAPS':>6}  {'LAST REPORT'}")
    print("-" * 74)
    for t in topics:
        gaps_str = str(t["gap_count"]) if t["gap_count"] is not None else "-"
        last = t["last_generated"] or "-"
        print(f"{t['slug']:<28} {t['fetched_papers']:>7} {t['local_files']:>6} {gaps_str:>6}  {last}")
    return 0


def cmd_profiles(args: argparse.Namespace, ws: Workspace) -> int:
    profiles = list_available_profiles(workspace_root=ws.root)
    if not profiles:
        print("No optional domain profiles found in profiles/. Core research-gap-finder runs discipline-agnostically without a profile.")
        return 0
    print(f"{'PROFILE':<20} {'DESCRIPTION'}")
    print("-" * 74)
    for p in profiles:
        print(f"{p['name']:<20} {p['description']}")
    return 0


def cmd_doctor(args: argparse.Namespace, ws: Workspace) -> int:
    print(f"research-gap-finder v{__version__}")
    print(f"Python:      {sys.version.split()[0]}")
    print(f"Workspace:   {ws.root}")
    pdf_info = pdf_backend_info()
    print(
        f"PDF backend: preferred={pdf_info['preferred']} "
        f"(pypdf={pdf_info['pypdf']}, pdftotext={pdf_info['pdftotext']}, pdfinfo={pdf_info['pdfinfo']})"
    )
    profs = [p["name"] for p in list_available_profiles(workspace_root=ws.root)]
    print(f"Profiles:    {', '.join(profs) if profs else 'none'}")

    if args.check_apis:
        print("\nChecking zero-API-key academic endpoints:")
        probes = [
            ("openalex", "https://api.openalex.org/works?per-page=1"),
            ("arxiv", "https://export.arxiv.org/api/query?search_query=all:test&max_results=1"),
            ("crossref", "https://api.crossref.org/works?rows=1"),
        ]
        for name, url in probes:
            try:
                data = http_get_bytes(url, timeout=8.0, retries=0)
                print(f"  - {name:<10} OK ({len(data)} bytes)")
            except Exception as exc:
                print(f"  - {name:<10} UNAVAILABLE ({exc})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rgf",
        description="Zero-API-key, evidence-grounded research-gap scanner and structured collaborative workspace.",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="Workspace root directory containing topics/ and comparisons/ (default: current directory).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize a structured topic folder under topics/<slug>/")
    p_init.add_argument("topic", help="Topic slug or name (e.g. rag-hallucinations)")
    p_init.add_argument("--name", help="Human-readable topic title")
    p_init.add_argument("--description", help="Short research-gap focus note")
    p_init.add_argument("--query", action="append", help="Default search query (repeatable)")
    p_init.add_argument("--sources", help=f"Comma-separated sources ({','.join(SOURCE_REGISTRY)})")
    p_init.add_argument("--year-from", type=int, help="Minimum publication year")
    p_init.add_argument("--year-to", type=int, help="Maximum publication year")
    p_init.add_argument("--doc-types", help="Comma-separated document types (e.g. article,preprint,review)")
    p_init.add_argument("--profile", help="Optional domain research profile name or JSON path (e.g. photovoltaics)")
    p_init.add_argument("--methods", help="Comma- or semicolon-separated custom methods (supports 'Label: alias1 | alias2')")
    p_init.add_argument("--contexts", help="Comma- or semicolon-separated custom contexts (supports 'Label: alias1 | alias2')")
    p_init.set_defaults(func=cmd_init)

    # fetch
    p_fetch = sub.add_parser("fetch", help="Fetch papers from free academic APIs into topics/<slug>/fetched/")
    p_fetch.add_argument("topic", help="Topic slug")
    p_fetch.add_argument("--query", action="append", help="Override query (repeatable; defaults to queries in topic.json)")
    p_fetch.add_argument("--sources", help=f"Comma-separated sources (default: {','.join(DEFAULT_SOURCES)})")
    p_fetch.add_argument("--limit", type=int, default=15, help="Max papers per source (supports pagination; default: 15)")
    p_fetch.add_argument("--year-from", type=int, help="Filter publications from year")
    p_fetch.add_argument("--year-to", type=int, help="Filter publications up to year")
    p_fetch.add_argument("--doc-types", help="Comma-separated document types (e.g. article,preprint,review)")
    p_fetch.add_argument("--exclude", help="Comma-separated terms to exclude from fetched results")
    p_fetch.add_argument("--download-pdfs", type=int, default=0, help="Download & parse up to N open-access PDFs for full-text gap mining")
    p_fetch.add_argument("--replace", action="store_true", help="Replace existing fetched papers instead of merging")
    p_fetch.set_defaults(func=cmd_fetch)

    # add
    p_add = sub.add_parser("add", help="Add specific papers to a topic by DOI or arXiv ID")
    p_add.add_argument("topic", help="Topic slug")
    p_add.add_argument("--doi", action="append", help="Paper DOI or doi.org URL (repeatable)")
    p_add.add_argument("--arxiv", action="append", help="arXiv ID or URL (repeatable)")
    p_add.add_argument("--download-pdf", action="store_true", help="Download open-access PDF if available and parse full text")
    p_add.set_defaults(func=cmd_add)

    # ingest
    p_ingest = sub.add_parser("ingest", help="Parse local PDFs/txt/md/bib/json files in topics/<slug>/papers/")
    p_ingest.add_argument("topic", help="Topic slug")
    p_ingest.set_defaults(func=cmd_ingest)

    # analyze
    p_analyze = sub.add_parser("analyze", help="Run all zero-API-key gap analyzers and generate Markdown + JSON reports")
    p_analyze.add_argument("topic", help="Topic slug")
    p_analyze.add_argument("--profile", help="Optional domain research profile name or JSON path")
    p_analyze.set_defaults(func=cmd_analyze)

    # scan (one-shot)
    p_scan = sub.add_parser("scan", help="One-shot init + fetch + ingest local papers + analyze gaps")
    p_scan.add_argument("topic", help="Topic slug")
    p_scan.add_argument("--name", help="Human-readable topic title (used if initializing)")
    p_scan.add_argument("--query", action="append", help="Search query (repeatable)")
    p_scan.add_argument("--sources", help=f"Comma-separated sources (default: {','.join(DEFAULT_SOURCES)})")
    p_scan.add_argument("--limit", type=int, default=15, help="Max papers per source (default: 15)")
    p_scan.add_argument("--year-from", type=int, help="Minimum publication year")
    p_scan.add_argument("--year-to", type=int, help="Maximum publication year")
    p_scan.add_argument("--doc-types", help="Comma-separated document types (e.g. article,preprint,review)")
    p_scan.add_argument("--exclude", help="Comma-separated terms to exclude from fetched results")
    p_scan.add_argument("--profile", help="Optional domain research profile name or JSON path")
    p_scan.add_argument("--download-pdfs", type=int, default=0, help="Download & parse up to N open-access PDFs")
    p_scan.add_argument("--methods", help="Comma- or semicolon-separated custom methods (supports 'Label: alias1 | alias2')")
    p_scan.add_argument("--contexts", help="Comma- or semicolon-separated custom contexts (supports 'Label: alias1 | alias2')")
    p_scan.add_argument("--replace", action="store_true", help="Replace existing fetched corpus")
    p_scan.add_argument("--offline", action="store_true", help="Skip API fetch; analyze only local & cached papers")
    p_scan.set_defaults(func=cmd_scan)

    # compare
    p_compare = sub.add_parser("compare", help="Compare 2+ topics to find cross-topic bridge gaps")
    p_compare.add_argument("topics", nargs="+", help="Two or more topic slugs to compare")
    p_compare.add_argument("--output", help="Custom output stem under comparisons/")
    p_compare.add_argument("--reanalyze", action="store_true", help="Re-run single-topic pipelines before comparing")
    p_compare.set_defaults(func=cmd_compare)

    # novelty (evidence-grounded overlap & gap-status audit)
    p_novelty = sub.add_parser("novelty", help="Audit candidate research topics for direct, mention-only, and partial overlaps")
    p_novelty.add_argument("--title", help="Candidate topic title (when using --group flags)")
    p_novelty.add_argument("--group", action="append", help="Required concept group 'Label: alias1 | alias2' (repeatable, >=2)")
    p_novelty.add_argument("--query", action="append", help="Extra targeted API query for the CLI candidate (repeatable)")
    p_novelty.add_argument("--spec", help="Path to JSON file listing multiple candidate topics to batch-audit")
    p_novelty.add_argument("--topic", action="append", help="Include cached papers from workspace topic slug (repeatable)")
    p_novelty.add_argument("--all-topics", action="store_true", help="Include cached papers across all workspace topics")
    p_novelty.add_argument("--sources", help=f"Comma-separated APIs for live check (default: {','.join(DEFAULT_SOURCES)})")
    p_novelty.add_argument("--limit", type=int, default=15, help="Max papers per query per source (default: 15)")
    p_novelty.add_argument("--year-from", type=int, help="Minimum publication year")
    p_novelty.add_argument("--year-to", type=int, help="Maximum publication year")
    p_novelty.add_argument("--doc-types", help="Comma-separated document types (e.g. article,preprint)")
    p_novelty.add_argument("--profile", help="Optional domain research profile name or JSON path")
    p_novelty.add_argument("--offline", action="store_true", help="Audit against cached workspace topics only without live API calls")
    p_novelty.add_argument("--output", help="Output filename stem under comparisons/ (default: novelty-audit)")
    p_novelty.set_defaults(func=cmd_novelty)

    # list & profiles
    p_list = sub.add_parser("list", help="List tracked topics and gap counts")
    p_list.set_defaults(func=cmd_list)

    p_profiles = sub.add_parser("profiles", help="List optional domain research profiles")
    p_profiles.set_defaults(func=cmd_profiles)

    # doctor
    p_doc = sub.add_parser("doctor", help="Check Python, PDF parser backends, profiles, and optional API reachability")
    p_doc.add_argument("--check-apis", action="store_true", help="Probe OpenAlex, arXiv, and Crossref connectivity")
    p_doc.set_defaults(func=cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    ws = Workspace(root=args.workspace)
    return int(args.func(args, ws))
