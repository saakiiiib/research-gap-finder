#!/usr/bin/env python3
"""Render `data/GITHUB_ECOSYSTEM_GUIDE.md` directly from live-collected JSON datasets."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

CATEGORY_META = [
    (
        "oa_resolvers_and_aggregators",
        "1. Open-Access Resolvers & Aggregators (Green / Gold / Hybrid / Bronze OA)",
        (
            "These projects index publisher OA journals, PubMed Central, and thousands of "
            "university institutional repositories to locate legal free copies — including "
            "Author Accepted Manuscripts (AAMs) — for DOIs that show a paywall on the publisher's site."
        ),
    ),
    (
        "route_ladder_and_oa_fetchers",
        "2. Multi-Layer Route-Ladder Fetchers & Legal OA Harvesters",
        (
            "End-to-end CLI tools, libraries, apps, and MCP servers that implement the legal "
            "'route ladder' pattern: Open Access resolvers first -> official publisher TDM APIs -> "
            "the user's own authenticated institutional library proxy -> metadata / ILL fallback."
        ),
    ),
    (
        "preprint_and_scholarly_apis",
        "3. Preprint Servers, Biomedical Full-Text & Scholarly Graph APIs",
        (
            "Clients and platforms for arXiv, bioRxiv/medRxiv, Semantic Scholar, Crossref, "
            "PubMed/PMC, Zenodo, and OSF Preprints. Matching a paywalled journal/conference paper "
            "to its legal preprint or PMC deposit frequently recovers the full manuscript legally."
        ),
    ),
    (
        "institutional_and_library_access",
        "4. Authorized Institutional Library Access, Federated SSO & Reference Managers",
        (
            "Tools that help researchers who belong to a university, hospital, or public/research "
            "library use their own legitimate subscription entitlements (SeamlessAccess/Shibboleth, "
            "EZproxy, OpenURL/ILL, Zotero, JabRef) without credential sharing or paywall bypass."
        ),
    ),
    (
        "publisher_tdm_apis",
        "5. Authorized Publisher Text & Data Mining (TDM) & Official OA APIs",
        (
            "Official publisher SDKs and community wrappers for programmatic full-text access via "
            "authorized API keys and institutional TDM entitlements (Springer Nature, Elsevier "
            "ScienceDirect, Wiley TDM, Crossref TDM)."
        ),
    ),
]


def _esc(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def main() -> int:
    repos_doc = json.loads((DATA_DIR / "github_repos.json").read_text(encoding="utf-8"))
    apis_doc = json.loads((DATA_DIR / "legal_access_apis.json").read_text(encoding="utf-8"))

    by_cat: dict[str, list[dict]] = defaultdict(list)
    for repo in repos_doc.get("repositories") or []:
        by_cat[repo["category"]].append(repo)

    lines: list[str] = [
        "# Legal Academic Paper Access: Curated GitHub Ecosystem Guide",
        "",
        f"> **Dataset snapshot:** `{repos_doc['collected_at_utc']}` | **Verified repositories:** `{repos_doc['total_repositories']}` | **Source datasets:** [`github_repos.json`](github_repos.json), [`github_repos.csv`](github_repos.csv), [`legal_access_apis.json`](legal_access_apis.json)",
        "",
        "## Scope & Legal Access Policy",
        "",
        repos_doc["scope_policy"],
        "",
        "Every repository listed below was verified live via the GitHub API (`gh api`) and audited "
        "to confirm it relies exclusively on legal Open Access repositories, preprint servers, "
        "official publisher TDM APIs, reference-manager workflows, or the user's own institutional "
        "library credentials. Shadow libraries and unauthorized paywall-bypass tools are intentionally excluded.",
        "",
        "## The Legal 'Route Ladder' for Paywalled Papers",
        "",
        "Across active GitHub tooling (notably [`drpwchen/paper-fetch`](https://github.com/drpwchen/paper-fetch), "
        "[`fermionoid/paper-fetcher`](https://github.com/fermionoid/paper-fetcher), [`Scriptbash/Wispar`](https://github.com/Scriptbash/Wispar), "
        "and [`JabRef/jabref`](https://github.com/JabRef/jabref)), the consensus legal workflow is a cascading route ladder:",
        "",
        "```text",
        "Input (DOI / arXiv ID / PMCID / Title)",
        "  ├─ Step 1: Metadata & Identifier Normalization (Crossref + OpenAlex + Semantic Scholar)",
        "  │            -> resolves authoritative title, authors, publisher, DOI, ArXiv ID, PMCID, ACL ID",
        "  ├─ Step 2: Legal Open-Access & Repository Resolvers (Zero Subscription Needed)",
        "  │            -> Unpaywall (Green/Gold/Hybrid/Bronze OA & AAMs)",
        "  │            -> OpenAlex (`best_oa_location` + all repository `locations`)",
        "  │            -> Europe PMC / PubMed Central (`?pdf=render` + JATS XML)",
        "  │            -> Semantic Scholar (`openAccessPdf` + ACL Anthology / ArXiv cross-links)",
        "  │            -> arXiv (direct ID or high-similarity title match for CS/Physics/Math preprints)",
        "  │            -> CORE v3 & OpenAIRE Graph (200M+ university/funder repository deposits)",
        "  │            -> DOAJ (verified Gold/Diamond OA journals)",
        "  │            -> OA repository landing pages (`<meta name=\"citation_pdf_url\">`)",
        "  ├─ Step 3: Official Publisher TDM APIs (Free Registration + Institutional Entitlement)",
        "  │            -> Springer Nature API / Elsevier ScienceDirect API / Wiley TDM API / Crossref TDM",
        "  ├─ Step 4: Your Own Institutional Library Access (Authorized Subscribers Only)",
        "  │            -> University EZproxy prefix, SeamlessAccess / OpenAthens / Shibboleth SSO,",
        "  │               or Library OpenURL + Interlibrary Loan (ILL)",
        "  └─ Step 5: Direct Author Request",
        "               -> Polite email to the corresponding author requesting a personal copy or AAM",
        "                  (permitted under nearly all publisher author-rights agreements)",
        "```",
        "",
        "> **Ecosystem Note (OA.Works / Open Access Button):** During live verification, "
        "[`oaworks/instantill-tombstone`](https://github.com/oaworks/instantill-tombstone) confirmed "
        "that OA.Works retired InstantILL in November 2025, and legacy Open Access Button API endpoints "
        "frequently return HTTP 410/502. `get-this-paper` keeps an optional `open_access_button` hook "
        "that degrades gracefully while relying primarily on active, live-verified APIs (Unpaywall, "
        "OpenAlex, Europe PMC, Semantic Scholar, arXiv, CORE, OpenAIRE, DOAJ, Crossref) and local "
        "author-request email generation.",
        "",
        "## Quick Comparison of Legal APIs",
        "",
        "| API | Tier | Auth / Key | Version Coverage | Docs |",
        "| --- | --- | --- | --- | --- |",
    ]

    for api in apis_doc.get("apis") or []:
        versions = ", ".join(api.get("versions_covered") or [])
        lines.append(
            f"| **{api['name']}** (`{api['id']}`) | `{api['tier']}` | {_esc(api['auth'])} | {versions} | {api['docs_url']} |"
        )

    lines.extend(["", "## Categorized GitHub Repository Catalog", ""])

    for cat_key, heading, intro in CATEGORY_META:
        cat_repos = by_cat.get(cat_key) or []
        lines.extend([f"### {heading}", "", intro, ""])
        lines.extend(
            [
                "| Repository | Stars | Lang | License | Status | Last Push | Access Mechanism & How It Helps |",
                "| --- | ---: | --- | --- | --- | --- | --- |",
            ]
        )
        for r in cat_repos:
            status = "Archived" if r.get("archived") else "Active"
            pushed = (r.get("pushed_at") or "")[:10] or "—"
            lang = r.get("language") or "—"
            lic = r.get("license") or "—"
            summary = f"**{_esc(r['access_mechanism'])}** — {_esc(r['how_it_helps'])}"
            if r.get("auth_required") and r["auth_required"] != "None":
                summary += f" *(Auth: {_esc(r['auth_required'])})*"
            lines.append(
                f"| [{r['full_name']}]({r['url']}) | {r['stars']:,} | {lang} | {lic} | {status} | {pushed} | {summary} |"
            )
        lines.append("")

    lines.extend(
        [
            "## Refreshing This Dataset",
            "",
            "Re-run the collector anytime using your authenticated `gh` CLI to pull fresh star counts, licenses, and push timestamps:",
            "",
            "```bash",
            "python3 get-this-paper/scripts/refresh_github_data.py",
            "python3 get-this-paper/scripts/render_ecosystem_guide.py",
            "```",
            "",
        ]
    )

    out_path = DATA_DIR / "GITHUB_ECOSYSTEM_GUIDE.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {out_path} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
