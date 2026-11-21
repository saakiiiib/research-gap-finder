"""Command-line interface for `get-this-paper` (`gtp`)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .http_client import DEFAULT_EMAIL, http_get_bytes
from .providers import ALL_PROVIDERS, DEFAULT_PROVIDERS
from .reporting import (
    DEFAULT_CATALOG_PATH,
    filter_github_catalog,
    format_resolution_markdown,
    format_resolution_text,
    load_github_catalog,
)
from .resolver import resolve_paper


def _parse_providers(raw: str | None) -> list[str] | None:
    if not raw:
        return None
    items = [p.strip().lower() for p in raw.split(",") if p.strip()]
    invalid = [p for p in items if p not in ALL_PROVIDERS]
    if invalid:
        raise ValueError(
            f"Unknown provider(s): {', '.join(invalid)}. Choose from: {', '.join(DEFAULT_PROVIDERS)}"
        )
    return items


def cmd_resolve(args: argparse.Namespace) -> int:
    providers = _parse_providers(args.providers)
    download_dir = Path(args.download_dir) if args.download else None
    result = resolve_paper(
        args.identifier,
        doi=args.doi,
        arxiv_id=args.arxiv,
        title=args.title,
        providers=providers,
        email=args.email,
        ezproxy_prefix=args.ezproxy_prefix,
        openurl_base=args.openurl_base,
        download_dir=download_dir,
        include_author_draft=args.author_draft,
        timeout=args.timeout,
    )

    if args.save_json:
        out_path = Path(args.save_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(result.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    if args.save_md:
        md_path = Path(args.save_md)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(format_resolution_markdown(result), encoding="utf-8")

    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    elif args.markdown:
        print(format_resolution_markdown(result))
    else:
        print(format_resolution_text(result, verbose=args.verbose))

    return 0


def _load_batch_items(args: argparse.Namespace) -> list[dict[str, str | None]]:
    items: list[dict[str, str | None]] = []

    if args.rgf_topic:
        topic_dir = Path(args.rgf_topic)
        papers_json = topic_dir / "fetched" / "papers.json"
        if not papers_json.exists():
            raise FileNotFoundError(
                f"Could not find fetched/papers.json under {topic_dir}"
            )
        payload = json.loads(papers_json.read_text(encoding="utf-8"))
        records = payload if isinstance(payload, list) else payload.get("papers") or []
        for rec in records:
            if not isinstance(rec, dict):
                continue
            if args.only_missing_pdf and (rec.get("has_full_text") or rec.get("local_path")):
                continue
            items.append(
                {
                    "raw": rec.get("doi") or rec.get("arxiv_id") or rec.get("title") or "",
                    "doi": rec.get("doi"),
                    "arxiv_id": rec.get("arxiv_id"),
                    "title": rec.get("title"),
                }
            )
        return items

    if args.input_file:
        src = Path(args.input_file)
        if not src.exists():
            raise FileNotFoundError(f"Input file not found: {src}")
        if src.suffix.lower() == ".csv":
            with src.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    doi = (row.get("doi") or row.get("DOI") or "").strip() or None
                    arxiv = (row.get("arxiv_id") or row.get("arxiv") or "").strip() or None
                    title = (row.get("title") or row.get("Title") or "").strip() or None
                    raw = doi or arxiv or title or ""
                    if raw:
                        items.append({"raw": raw, "doi": doi, "arxiv_id": arxiv, "title": title})
        else:
            for line in src.read_text(encoding="utf-8").splitlines():
                cleaned = line.strip()
                if cleaned and not cleaned.startswith("#"):
                    items.append({"raw": cleaned, "doi": None, "arxiv_id": None, "title": None})
        return items

    raise ValueError("Provide either --input-file or --rgf-topic for batch resolution.")


def cmd_batch(args: argparse.Namespace) -> int:
    providers = _parse_providers(args.providers)
    items = _load_batch_items(args)
    if args.limit is not None and args.limit > 0:
        items = items[: args.limit]

    download_dir: Path | None = None
    if args.download:
        if args.download_dir:
            download_dir = Path(args.download_dir)
        elif args.rgf_topic:
            download_dir = Path(args.rgf_topic) / "papers"
        else:
            download_dir = Path("downloaded_oa_pdfs")

    results: list[dict[str, Any]] = []
    oa_count = 0
    dl_count = 0

    for idx, item in enumerate(items, 1):
        res = resolve_paper(
            item["raw"],
            doi=item["doi"],
            arxiv_id=item["arxiv_id"],
            title=item["title"],
            providers=providers,
            email=args.email,
            ezproxy_prefix=args.ezproxy_prefix,
            openurl_base=args.openurl_base,
            download_dir=download_dir,
            include_author_draft=args.author_draft,
            timeout=args.timeout,
        )
        if res.oa_found:
            oa_count += 1
        if res.downloaded_pdf_path:
            dl_count += 1
        results.append(res.to_dict())
        status_tag = "OA-FOUND" if res.oa_found else "PAYWALLED"
        best_url = res.best_candidate.url if res.best_candidate else "-"
        label = res.query.doi or res.query.arxiv_id or (res.query.title or "")[:55]
        print(f"[{idx:2d}/{len(items)}] {status_tag:9s} | {label:42s} | {best_url}")

    summary = {
        "total": len(results),
        "legal_oa_found": oa_count,
        "pdfs_downloaded": dl_count,
        "paywalled_no_oa_indexed": len(results) - oa_count,
        "results": results,
    }
    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nSaved batch dossier JSON: {out_path}")

    print(
        f"\nBatch summary: {oa_count}/{len(results)} resolved to legal Open Access"
        + (f" ({dl_count} PDF(s) downloaded to {download_dir})" if download_dir else "")
    )
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog_file) if args.catalog_file else DEFAULT_CATALOG_PATH
    catalog = load_github_catalog(catalog_path)
    repos = filter_github_catalog(
        catalog,
        category=args.category,
        language=args.language,
        query=args.query,
        include_archived=not args.active_only,
    )
    if args.limit and args.limit > 0:
        repos = repos[: args.limit]

    if args.json:
        print(json.dumps(repos, indent=2, ensure_ascii=False))
        return 0

    print(
        f"Curated Legal Paper-Access GitHub Catalog "
        f"(showing {len(repos)} of {catalog.get('total_repositories', len(repos))} repos | "
        f"collected {catalog.get('collected_at_utc', 'unknown')})"
    )
    print("-" * 100)
    print(f"{'STARS':>6s}  {'REPOSITORY':44s}  {'LANG':11s}  {'CATEGORY'}")
    print("-" * 100)
    for r in repos:
        arch = " [ARCHIVED]" if r.get("archived") else ""
        print(
            f"{int(r.get('stars') or 0):6d}  {r['full_name']:44s}  "
            f"{(r.get('language') or '-'):11s}  {r.get('category')}{arch}"
        )
        print(f"        Mechanism: {r.get('access_mechanism')}")
        print(f"        URL:       {r.get('url')}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    print(f"get-this-paper v{__version__}")
    print(f"Python:                {sys.version.split()[0]}")
    print(f"Default providers:     {', '.join(DEFAULT_PROVIDERS)}")
    print(f"Unpaywall email:       {os.environ.get('UNPAYWALL_EMAIL') or DEFAULT_EMAIL + ' (default)'}")
    print(f"CORE_API_KEY:          {'set' if os.environ.get('CORE_API_KEY') else 'not set (optional; avoids HTTP 429)'}")
    print(f"SEMANTIC_SCHOLAR_KEY:  {'set' if os.environ.get('SEMANTIC_SCHOLAR_API_KEY') else 'not set (optional; higher rate limit)'}")
    print(f"EZPROXY_PREFIX:        {os.environ.get('EZPROXY_PREFIX') or 'not set (optional university library proxy)'}")
    print(f"Local GitHub catalog:  {DEFAULT_CATALOG_PATH} ({'exists' if DEFAULT_CATALOG_PATH.exists() else 'missing'})")

    if args.check_apis:
        print("\nLive Legal API Health Check (DOI 10.1038/nature14539):")
        probes = [
            ("Crossref", "https://api.crossref.org/works/10.1038%2Fnature14539"),
            ("Unpaywall", f"https://api.unpaywall.org/v2/10.1038%2Fnature14539?email={os.environ.get('UNPAYWALL_EMAIL') or DEFAULT_EMAIL}"),
            ("OpenAlex", "https://api.openalex.org/works/https%3A%2F%2Fdoi.org%2F10.1038%2Fnature14539"),
            ("Europe PMC", "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1038/nature14539&format=json&pageSize=1"),
            ("arXiv", "https://export.arxiv.org/api/query?id_list=1706.03762"),
            ("OpenAIRE", "https://api.openaire.eu/graph/v1/researchProducts?pid=10.1038/nature14539"),
            ("DOAJ", "https://doaj.org/api/search/articles/doi:10.1371/journal.pone.0000308"),
        ]
        for name, url in probes:
            try:
                http_get_bytes(url, timeout=10.0, retries=0)
                print(f"  [OK]   {name}")
            except Exception as exc:
                print(f"  [WARN] {name}: {exc}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gtp",
        description=(
            "get-this-paper: Legal multi-source Open Access, preprint, institutional-proxy, "
            "and author-request paper resolver + curated GitHub ecosystem catalog."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # resolve
    p_res = sub.add_parser(
        "resolve",
        help="Resolve a DOI, DOI URL, arXiv ID, PMCID, or paper title across legal OA APIs",
    )
    p_res.add_argument("identifier", nargs="?", help="DOI, DOI URL, arXiv ID/URL, PMCID, or paper title")
    p_res.add_argument("--doi", help="Explicit DOI")
    p_res.add_argument("--arxiv", help="Explicit arXiv ID")
    p_res.add_argument("--title", help="Explicit paper title")
    p_res.add_argument(
        "--providers",
        help=f"Comma-separated subset of providers ({','.join(DEFAULT_PROVIDERS)})",
    )
    p_res.add_argument("--email", help="Contact email for Unpaywall & OpenAlex polite pool")
    p_res.add_argument("--ezproxy-prefix", help="Your own university EZproxy prefix URL")
    p_res.add_argument("--openurl-base", help="Your own library OpenURL / ILL base URL")
    p_res.add_argument("--download", action="store_true", help="Download the best verified legal OA PDF")
    p_res.add_argument("--download-dir", default="downloads", help="Directory for downloaded legal OA PDFs")
    p_res.add_argument("--author-draft", action="store_true", help="Always include a polite author-request email draft")
    p_res.add_argument("--json", action="store_true", help="Output JSON to stdout")
    p_res.add_argument("--markdown", action="store_true", help="Output Markdown dossier to stdout")
    p_res.add_argument("--save-json", help="Save JSON dossier to a file path")
    p_res.add_argument("--save-md", help="Save Markdown dossier to a file path")
    p_res.add_argument("--verbose", action="store_true", help="Show full provider audit trail")
    p_res.add_argument("--timeout", type=float, default=18.0, help="HTTP timeout per provider in seconds")
    p_res.set_defaults(func=cmd_resolve)

    # batch
    p_batch = sub.add_parser(
        "batch",
        help="Batch-resolve a text/CSV list of DOIs/titles OR a research-gap-finder topic folder",
    )
    p_batch.add_argument("--input-file", help="Path to a .txt (one DOI/title per line) or .csv file")
    p_batch.add_argument(
        "--rgf-topic",
        help="Path to a research-gap-finder topic directory (e.g., topics/rag-hallucinations)",
    )
    p_batch.add_argument(
        "--only-missing-pdf",
        action="store_true",
        help="With --rgf-topic, skip papers that already have local full text",
    )
    p_batch.add_argument("--providers", help="Comma-separated subset of providers")
    p_batch.add_argument("--email", help="Contact email for Unpaywall & OpenAlex polite pool")
    p_batch.add_argument("--ezproxy-prefix", help="Your own university EZproxy prefix URL")
    p_batch.add_argument("--openurl-base", help="Your own library OpenURL / ILL base URL")
    p_batch.add_argument("--download", action="store_true", help="Download verified legal OA PDFs")
    p_batch.add_argument("--download-dir", help="Destination folder for downloaded legal OA PDFs")
    p_batch.add_argument("--author-draft", action="store_true", help="Include author-request drafts for all papers")
    p_batch.add_argument("--output-json", help="Save full batch resolution JSON report")
    p_batch.add_argument("--limit", type=int, help="Maximum number of papers to process")
    p_batch.add_argument("--timeout", type=float, default=18.0, help="HTTP timeout per provider in seconds")
    p_batch.set_defaults(func=cmd_batch)

    # catalog
    p_cat = sub.add_parser(
        "catalog",
        help="Search and filter the curated local GitHub dataset of legal paper-access repos",
    )
    p_cat.add_argument("--category", help="Filter by category (e.g., oa_resolvers_and_aggregators, route_ladder_and_oa_fetchers, preprint_and_scholarly_apis, institutional_and_library_access, publisher_tdm_apis)")
    p_cat.add_argument("--language", help="Filter by primary programming language (e.g., Python, JavaScript, R)")
    p_cat.add_argument("--query", "-q", help="Substring search across repo names, descriptions, topics, and mechanisms")
    p_cat.add_argument("--active-only", action="store_true", help="Exclude archived GitHub repositories")
    p_cat.add_argument("--limit", type=int, help="Limit rows displayed")
    p_cat.add_argument("--json", action="store_true", help="Print matching entries as JSON")
    p_cat.add_argument("--catalog-file", help="Optional custom path to github_repos.json")
    p_cat.set_defaults(func=cmd_catalog)

    # doctor
    p_doc = sub.add_parser("doctor", help="Check local environment, optional keys, and live legal API health")
    p_doc.add_argument("--check-apis", action="store_true", help="Run live HTTP checks against legal OA APIs")
    p_doc.set_defaults(func=cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "resolve" and not any([args.identifier, args.doi, args.arxiv, args.title]):
        parser.error("resolve requires an identifier or at least one of --doi, --arxiv, or --title")
    try:
        return int(args.func(args))
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
