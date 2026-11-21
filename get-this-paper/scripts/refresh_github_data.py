#!/usr/bin/env python3
"""Collect and refresh verified GitHub metadata for legal academic paper-access repositories.

Uses the authenticated `gh` CLI (`gh api repos/<owner>/<repo>`) so all star counts,
licenses, languages, archive flags, topics, and timestamps reflect live GitHub data.

Scope policy:
    Strictly legal, authorized scholarly access methods only:
    - Green / Gold / Hybrid / Bronze Open Access resolvers and aggregators
    - Preprint and institutional repository APIs
    - Authorized institutional library proxies (EZproxy / OpenAthens / SeamlessAccess)
    - Authorized publisher Text & Data Mining (TDM) APIs
    - Reference managers, OA harvesters, and author-request / ILL workflows
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

# Curated, README-audited legal paper-access GitHub repositories.
CURATED_REPOS: list[dict[str, Any]] = [
    # ------------------------------------------------------------------
    # 1. Open-Access Resolvers & Aggregators (Green / Gold / Bronze OA)
    # ------------------------------------------------------------------
    {
        "full_name": "ourresearch/oadoi",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Green/Gold/Hybrid/Bronze OA DOI resolver backend (Unpaywall)",
        "auth_required": "Email parameter (free)",
        "how_it_helps": "Powers api.unpaywall.org/v2/<doi>, indexing 50,000+ journals and repositories to surface legal OA PDFs and Author Accepted Manuscripts (AAMs) for paywalled DOIs.",
    },
    {
        "full_name": "ourresearch/unpaywall-extension",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Browser extension (Chrome/Firefox) OA overlay",
        "auth_required": "None",
        "how_it_helps": "Automatically displays a green tab on paywalled journal pages whenever a legal free OA copy exists in an institutional repository, PMC, or preprint server.",
    },
    {
        "full_name": "ropensci/roadoi",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "R client for Unpaywall API",
        "auth_required": "Email parameter (free)",
        "how_it_helps": "Batch-checks DOI lists from R to retrieve legal open-access URLs, version types (published/accepted/submitted), and repository provenance.",
    },
    {
        "full_name": "ourresearch/openalex-elastic-api",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Open scholarly catalog API backend (250M+ works)",
        "auth_required": "None (polite mailto recommended)",
        "how_it_helps": "Indexes primary and alternate OA locations (repositories, preprints, publisher OA) across 250M+ scholarly works with zero paywall.",
    },
    {
        "full_name": "ourresearch/openalex-walden",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "OpenAlex scholarly metadata & OA ingestion pipeline",
        "auth_required": "None",
        "how_it_helps": "Documents how OpenAlex harvests and links OA locations, DOIs, Crossref records, and repository full texts.",
    },
    {
        "full_name": "J535D165/pyalex",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Python client for OpenAlex API",
        "auth_required": "None (email recommended for polite pool)",
        "how_it_helps": "Clean Python interface for querying works by DOI/title and extracting `best_oa_location` and all `locations` PDF URLs.",
    },
    {
        "full_name": "oacore/pyoacore",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Python client for CORE API (global OA repository aggregator)",
        "auth_required": "Free CORE API key recommended",
        "how_it_helps": "Searches CORE's index of 200M+ open-access papers harvested directly from university institutional repositories worldwide.",
    },
    {
        "full_name": "oacore/reader",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Academic PDF reader integrated with CORE",
        "auth_required": "None",
        "how_it_helps": "Open-source web PDF viewer tailored for reading and linking CORE open-access scholarly manuscripts.",
    },
    {
        "full_name": "DOAJ/doaj",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Directory of Open Access Journals platform & API",
        "auth_required": "None for search/article lookup",
        "how_it_helps": "Authoritative index of peer-reviewed Gold OA journals with direct full-text URLs and Creative Commons license metadata.",
    },
    {
        "full_name": "internetarchive/fatcat",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Versioned scholarly metadata & preservation catalog",
        "auth_required": "None",
        "how_it_helps": "Tracks long-term archival OA copies preserved in the Internet Archive, institutional repositories, and Wayback snapshots of OA works.",
    },
    {
        "full_name": "internetarchive/fatcat-scholar",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Internet Archive Scholar full-text OA search engine",
        "auth_required": "None",
        "how_it_helps": "Provides full-text search and legal archival access to millions of preserved open-access and public-domain research papers.",
    },
    {
        "full_name": "openaire/iis",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "OpenAIRE Graph & European repository aggregation",
        "auth_required": "None for public Graph API",
        "how_it_helps": "Connects paywalled DOIs to funded open-access repository deposits across European and international repositories (Zenodo, HAL, institutional repos).",
    },
    {
        "full_name": "oaworks/plugin",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "Open Access Button browser extension (legacy/community)",
        "auth_required": "None",
        "how_it_helps": "Pioneered combining OA repository lookup with direct polite requests to authors; note OA.Works sunsetted InstantILL in Nov 2025.",
    },
    {
        "full_name": "oaworks/oa-report",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "OA compliance & availability tracking tool",
        "auth_required": "None",
        "how_it_helps": "Tracks open-access availability and funder-mandated repository deposits across scholarly outputs.",
    },
    {
        "full_name": "otzbergnet/libHelper",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "macOS Safari extension (Open Access Helper)",
        "auth_required": "None (optional institutional proxy config)",
        "how_it_helps": "Combines Unpaywall/CORE OA lookup with optional user-configured institutional EZproxy / OpenURL resolver links.",
    },
    {
        "full_name": "otzbergnet/oaHelperiOS",
        "category": "oa_resolvers_and_aggregators",
        "access_mechanism": "iOS Safari extension (Open Access Helper)",
        "auth_required": "None (optional institutional proxy config)",
        "how_it_helps": "Finds legal OA versions of paywalled articles on iOS and routes subscribed content through the user's own library proxy.",
    },
    # ------------------------------------------------------------------
    # 2. Multi-Layer Route-Ladder Fetchers & Legal OA Harvesters
    # ------------------------------------------------------------------
    {
        "full_name": "drpwchen/paper-fetch",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Multi-layer legal route ladder: OA -> Publisher TDM APIs -> User Library Proxy",
        "auth_required": "Email for Unpaywall; optional TDM keys & own library account",
        "how_it_helps": "Reference architecture for strictly legal DOI-to-PDF resolution: checks Unpaywall, S2, PMC/Europe PMC, repository citation_pdf_url, official publisher TDM APIs, and user's own EZproxy.",
    },
    {
        "full_name": "fermionoid/paper-fetcher",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "3-layer CLI & MCP server: OA (Unpaywall/arXiv) -> User EZproxy -> S2 metadata",
        "auth_required": "Optional user university EZproxy login",
        "how_it_helps": "Fetches full-text papers legally by trying Unpaywall and arXiv first, then falling back to the user's own authenticated university EZproxy session.",
    },
    {
        "full_name": "kermitt2/article_dataset_builder",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Fault-tolerant batch Open Access PDF harvester & XML ingester",
        "auth_required": "None",
        "how_it_helps": "Harvests large collections of legal OA PDFs from DOI/PMID/PMCID lists via Unpaywall, PMC, and institutional repositories while respecting fair use.",
    },
    {
        "full_name": "kermitt2/biblio_glutton_harvester",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Unpaywall-backed OA PDF/XML harvester",
        "auth_required": "None",
        "how_it_helps": "Batch-downloads open-access PDFs and JATS XML full text using the Unpaywall dataset and PubMed Central.",
    },
    {
        "full_name": "jonatasgrosman/findpapers",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Multi-database scholarly search & OA PDF downloader",
        "auth_required": "Optional API keys for IEEE/Scopus/PubMed",
        "how_it_helps": "Unified Python library searching arXiv, bioRxiv, medRxiv, PubMed, IEEE, Scopus, and OpenAlex with structured download workflows.",
    },
    {
        "full_name": "jannisborn/paperscraper",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Bibliometrics & OA PDF fetcher (PubMed, arXiv, bioRxiv, medRxiv, chemRxiv)",
        "auth_required": "None (optional Elsevier/Wiley TDM keys)",
        "how_it_helps": "Queries preprint servers and PubMed, with dedicated helpers for fetching legal full-text PDFs from OA sources and authorized TDM endpoints.",
    },
    {
        "full_name": "Scriptbash/Wispar",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Cross-platform journal reader combining Unpaywall + User EZproxy",
        "auth_required": "None (optional institutional EZproxy)",
        "how_it_helps": "Mobile/desktop research app using Crossref & OpenAlex for discovery, Unpaywall for legal OA copies, and user-configured EZproxy for subscribed journals.",
    },
    {
        "full_name": "ropensci-archive/fulltext",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "R full-text retrieval across OA & authorized publisher APIs (archived reference)",
        "auth_required": "Optional publisher TDM keys",
        "how_it_helps": "Well-documented R reference design for multi-source scholarly full-text discovery across Crossref, PLOS, BMC, arXiv, bioRxiv, and Elsevier.",
    },
    {
        "full_name": "Future-House/paper-qa",
        "category": "route_ladder_and_oa_fetchers",
        "access_mechanism": "Scientific literature QA with OA retrieval integrations",
        "auth_required": "LLM API key + optional S2/Crossref keys",
        "how_it_helps": "Demonstrates combining scholarly search APIs with local PDF corpora and legal open-access full-text ingestion.",
    },
    # ------------------------------------------------------------------
    # 3. Preprint Servers, Biomedical Full-Text & Scholarly Graph APIs
    # ------------------------------------------------------------------
    {
        "full_name": "lukasschwab/arxiv.py",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Python wrapper for arXiv API",
        "auth_required": "None",
        "how_it_helps": "Finds free legal preprint versions of paywalled CS, physics, math, economics, and statistics papers by title, author, or arXiv ID.",
    },
    {
        "full_name": "blazickjp/arxiv-mcp-server",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Local MCP server for arXiv search & full-text/LaTeX reading",
        "auth_required": "None",
        "how_it_helps": "Gives AI coding/research workflows structured search, download, and full-text access to arXiv preprints.",
    },
    {
        "full_name": "danielnsilva/semanticscholar",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Python client for Semantic Scholar Academic Graph API",
        "auth_required": "Optional free API key for higher rate limits",
        "how_it_helps": "Resolves DOIs/titles to `openAccessPdf` links and cross-links external IDs (ArXiv, PubMedCentral, ACL, DBLP) to uncover free legal copies.",
    },
    {
        "full_name": "CrossRef/rest-api-doc",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Official Crossref REST API & TDM link documentation",
        "auth_required": "None (polite mailto header recommended)",
        "how_it_helps": "Documents how to inspect publisher-supplied `license` and `link` (`intended-application: text-mining`) fields on any DOI.",
    },
    {
        "full_name": "sckott/habanero",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Python client for Crossref API & DOI content negotiation",
        "auth_required": "None (mailto recommended)",
        "how_it_helps": "Resolves DOI metadata, extracts official publisher OA/TDM links, and retrieves BibTeX/CSL-JSON records.",
    },
    {
        "full_name": "fabiobatalha/crossrefapi",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Python wrapper for Crossref Works API",
        "auth_required": "None (polite etiquette supported)",
        "how_it_helps": "Lightweight Python interface for resolving DOI metadata, author lists, and full-text links from Crossref.",
    },
    {
        "full_name": "ropensci/rcrossref",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "R client for Crossref APIs & TDM links",
        "auth_required": "None",
        "how_it_helps": "Provides `cr_ft_links()` and DOI resolution utilities in R for locating publisher full-text and OA links.",
    },
    {
        "full_name": "metapub/metapub",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Python NCBI E-utilities & PubMed/PMC full-text toolkit",
        "auth_required": "Optional free NCBI API key",
        "how_it_helps": "Converts DOIs/PMIDs to PMCIDs via NCBI services and locates free full-text articles in PubMed Central and publisher OA endpoints.",
    },
    {
        "full_name": "cyanheads/pubmed-mcp-server",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "MCP server for PubMed, Europe PMC & Unpaywall full-text retrieval",
        "auth_required": "Optional NCBI API key / Unpaywall email",
        "how_it_helps": "Chains PubMed/Europe PMC full-text XML & PDF discovery with Unpaywall legal OA lookup for biomedical literature.",
    },
    {
        "full_name": "jacquerie/biorxiv-cli",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Python CLI & wrapper for bioRxiv/medRxiv API",
        "auth_required": "None",
        "how_it_helps": "Matches published biomedical/clinical DOIs to their free legal bioRxiv/medRxiv preprint versions via the official API.",
    },
    {
        "full_name": "nicholasmfraser/rbiorxiv",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "R client for bioRxiv & medRxiv API",
        "auth_required": "None",
        "how_it_helps": "Queries bioRxiv/medRxiv metadata and `pubs` endpoints that link published journal DOIs back to open preprints.",
    },
    {
        "full_name": "zenodo/zenodo-rdm",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "Open-access repository platform (CERN / InvenioRDM)",
        "auth_required": "None for public search/download",
        "how_it_helps": "Hosts legal open-access papers, preprints, postprints, and companion datasets with public REST APIs.",
    },
    {
        "full_name": "CenterForOpenScience/osf.io",
        "category": "preprint_and_scholarly_apis",
        "access_mechanism": "OSF Preprints & open repository platform (PsyArXiv, SocArXiv, etc.)",
        "auth_required": "None for public API",
        "how_it_helps": "Aggregates legal preprints and author manuscripts across 20+ community preprint servers via the OSF API.",
    },
    # ------------------------------------------------------------------
    # 4. Institutional Library Access, Federated SSO & Reference Managers
    # ------------------------------------------------------------------
    {
        "full_name": "TheIdentitySelector/thiss-js",
        "category": "institutional_and_library_access",
        "access_mechanism": "SeamlessAccess federated institutional SSO selector (SAML/Shibboleth)",
        "auth_required": "User's institutional affiliation credentials",
        "how_it_helps": "Open-source core of SeamlessAccess, letting researchers sign in seamlessly via their university/library subscription on publisher platforms.",
    },
    {
        "full_name": "tom5760/chrome-ezproxy",
        "category": "institutional_and_library_access",
        "access_mechanism": "Browser extension for one-click university EZproxy redirect",
        "auth_required": "User's university library credentials",
        "how_it_helps": "Rewrites a paywalled publisher URL through your own university's EZproxy prefix so you can access journals your library already subscribes to.",
    },
    {
        "full_name": "tom5760/ezproxy-db",
        "category": "institutional_and_library_access",
        "access_mechanism": "Community-maintained database of university EZproxy URLs",
        "auth_required": "None (public directory)",
        "how_it_helps": "Helps researchers quickly look up their own institution's official EZproxy prefix URL for library access.",
    },
    {
        "full_name": "kent-state-university-libraries/oclc-ezproxy-database-stanzas",
        "category": "institutional_and_library_access",
        "access_mechanism": "Structured publisher EZproxy configuration stanzas",
        "auth_required": "None",
        "how_it_helps": "Machine-readable catalog of how major academic publishers integrate with institutional EZproxy authentication.",
    },
    {
        "full_name": "ajspadial-science/canciella",
        "category": "institutional_and_library_access",
        "access_mechanism": "Open-source institutional library proxy alternative to EZproxy",
        "auth_required": "Institutional deployment",
        "how_it_helps": "Free-software proxy infrastructure enabling libraries to provide remote authenticated access to subscribed journals.",
    },
    {
        "full_name": "zotero/zotero",
        "category": "institutional_and_library_access",
        "access_mechanism": "Open-source reference manager with built-in Unpaywall OA PDF lookup & institutional proxy redirection",
        "auth_required": "None (optional university proxy)",
        "how_it_helps": "Automatically locates legal OA PDFs via Unpaywall/repositories ('Find Available PDF') and transparently remembers your institutional library proxies.",
    },
    {
        "full_name": "zotero/translators",
        "category": "institutional_and_library_access",
        "access_mechanism": "Site translators for 600+ publisher & repository sites",
        "auth_required": "None",
        "how_it_helps": "Shows exact metadata and legal PDF link extraction rules across publisher pages, institutional repositories, and preprint servers.",
    },
    {
        "full_name": "Xevos117/mcp-zotero",
        "category": "institutional_and_library_access",
        "access_mechanism": "MCP server for Zotero library management & OA PDF lookup",
        "auth_required": "Local Zotero / Zotero API key",
        "how_it_helps": "Bridges DOI resolution, Open Access PDF discovery, and a researcher's existing Zotero PDF library.",
    },
    {
        "full_name": "JabRef/jabref",
        "category": "institutional_and_library_access",
        "access_mechanism": "Open-source BibTeX manager with legal multi-source full-text fetchers",
        "auth_required": "None (optional institutional OpenURL / TDM keys)",
        "how_it_helps": "Implements modular Java full-text fetchers for Unpaywall, arXiv, DOAJ, OpenAlex, PMC, IEEE, Springer, and institutional OpenURL resolvers.",
    },
    {
        "full_name": "ourresearch/get-unsub",
        "category": "institutional_and_library_access",
        "access_mechanism": "Library subscription & OA/ILL fulfillment analytics (Unsub)",
        "auth_required": "None for open source code",
        "how_it_helps": "Models how much of a paywalled publisher catalog is already legally accessible via Green/Gold OA and Interlibrary Loan (ILL).",
    },
    # ------------------------------------------------------------------
    # 5. Authorized Publisher Text & Data Mining (TDM) & OA APIs
    # ------------------------------------------------------------------
    {
        "full_name": "springernature/springernature_api_client",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Official Springer Nature Python API client (Metadata, OA & TDM)",
        "auth_required": "Free Springer Nature API key (TDM key for subscribed full text)",
        "how_it_helps": "Official programmatic access to Springer Nature Open Access full text (JATS XML) and authorized institutional TDM full text.",
    },
    {
        "full_name": "nils-herrmann/sprynger",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Modern Python wrapper for Springer Nature APIs",
        "auth_required": "Springer Nature API key",
        "how_it_helps": "Ergonomic Python access to Springer Nature Metadata, Open Access, and authorized TDM endpoints.",
    },
    {
        "full_name": "pybliometrics-dev/pybliometrics",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Python wrapper for Elsevier Scopus & ScienceDirect APIs",
        "auth_required": "Elsevier API key (+ institutional token for subscribed full text)",
        "how_it_helps": "Standard academic library for authorized ScienceDirect full-text retrieval and Scopus bibliometrics on institutional networks.",
    },
    {
        "full_name": "ElsevierDev/elsapy",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Official Elsevier ScienceDirect/Scopus Python SDK (archived reference)",
        "auth_required": "Elsevier API key (+ institutional token)",
        "how_it_helps": "Reference implementation for Elsevier's official ScienceDirect Full-Text API (XML/text) for entitled researchers.",
    },
    {
        "full_name": "repub/Wiley-TDM-Examples",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Official-pattern examples for Wiley TDM & Crossref APIs",
        "auth_required": "Wiley TDM client token (free registration for non-commercial TDM)",
        "how_it_helps": "Shows how researchers with institutional subscriptions register a Wiley TDM token (`Wiley-TDM-Client-Token`) to legally download PDFs by DOI.",
    },
    {
        "full_name": "omidcodes/wiley-open-access-pdf-downloader",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Wiley Online Library SRU Open-Access PDF downloader",
        "auth_required": "None (Open Access articles only)",
        "how_it_helps": "Queries Wiley's public SRU endpoint, strictly filters to Open Access articles, and downloads their legal PDFs.",
    },
    {
        "full_name": "ropensci-archive/crminer",
        "category": "publisher_tdm_apis",
        "access_mechanism": "Crossref TDM full-text client in R (archived reference)",
        "auth_required": "Publisher TDM click-through / API tokens where required",
        "how_it_helps": "Demonstrates how Crossref TDM full-text link headers work with authorized publisher TDM tokens.",
    },
]


def fetch_repo_metadata(full_name: str) -> dict[str, Any] | None:
    proc = subprocess.run(
        ["gh", "api", f"repos/{full_name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(f"WARN: failed to fetch {full_name}: {proc.stderr.strip()}", file=sys.stderr)
        return None
    raw = json.loads(proc.stdout)
    lic = raw.get("license") or {}
    return {
        "full_name": raw["full_name"],
        "url": raw["html_url"],
        "homepage": raw.get("homepage") or "",
        "description": (raw.get("description") or "").strip(),
        "stars": int(raw.get("stargazers_count") or 0),
        "forks": int(raw.get("forks_count") or 0),
        "open_issues": int(raw.get("open_issues_count") or 0),
        "language": raw.get("language") or "",
        "license": lic.get("spdx_id") or "",
        "archived": bool(raw.get("archived")),
        "topics": raw.get("topics") or [],
        "default_branch": raw.get("default_branch") or "",
        "created_at": raw.get("created_at") or "",
        "pushed_at": raw.get("pushed_at") or "",
    }


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    collected_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    records: list[dict[str, Any]] = []

    for entry in CURATED_REPOS:
        meta = fetch_repo_metadata(entry["full_name"])
        if not meta:
            continue
        merged = {
            **meta,
            "category": entry["category"],
            "access_mechanism": entry["access_mechanism"],
            "auth_required": entry["auth_required"],
            "how_it_helps": entry["how_it_helps"],
        }
        records.append(merged)

    # Sort cleanly by category order then stars descending
    category_order = {
        "oa_resolvers_and_aggregators": 0,
        "route_ladder_and_oa_fetchers": 1,
        "preprint_and_scholarly_apis": 2,
        "institutional_and_library_access": 3,
        "publisher_tdm_apis": 4,
    }
    records.sort(key=lambda r: (category_order.get(r["category"], 99), -r["stars"], r["full_name"].lower()))

    json_payload = {
        "schema_version": "1.0",
        "collected_at_utc": collected_at,
        "scope_policy": (
            "Strictly legal and authorized scholarly paper access methods only: "
            "Green/Gold/Hybrid/Bronze Open Access resolvers, preprint & institutional repositories, "
            "authorized institutional library proxies/SSO, official publisher TDM APIs, and "
            "reference managers / author-request workflows. Excludes shadow libraries and "
            "unauthorized paywall-bypass tools."
        ),
        "total_repositories": len(records),
        "categories": sorted({r["category"] for r in records}, key=lambda c: category_order.get(c, 99)),
        "repositories": records,
    }

    json_path = DATA_DIR / "github_repos.json"
    json_path.write_text(json.dumps(json_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csv_path = DATA_DIR / "github_repos.csv"
    fieldnames = [
        "category",
        "full_name",
        "stars",
        "forks",
        "language",
        "license",
        "archived",
        "pushed_at",
        "access_mechanism",
        "auth_required",
        "description",
        "how_it_helps",
        "url",
        "homepage",
        "topics",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for r in records:
            row = {k: r.get(k, "") for k in fieldnames}
            row["topics"] = ";".join(r.get("topics") or [])
            writer.writerow(row)

    print(f"Saved {len(records)} verified repositories to:")
    print(f"  - {json_path}")
    print(f"  - {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
