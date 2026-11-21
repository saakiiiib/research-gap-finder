# `get-this-paper` (`gtp`)

A self-contained **legal paper-access research dataset + zero-dependency Python CLI resolver** inside [`research-gap-finder`](../README.md).

When a paper DOI hits a publisher paywall, `get-this-paper` helps you:
1. **Automatically locate free, legal Open Access copies** (Green OA institutional repository deposits, Author Accepted Manuscripts, Gold/Diamond OA journals, PubMed Central / Europe PMC full texts, and legal preprints) by walking a multi-source **Legal Route Ladder**.
2. **Generate authorized institutional access links** (your own university EZproxy prefix or library OpenURL/ILL resolver) and **official publisher TDM API hints** (Elsevier, Springer Nature, Wiley, Crossref TDM).
3. **Draft a polite direct author-request email** whenever no free OA version is indexed.
4. **Browse and refresh a curated, live-verified dataset of 55 legitimate GitHub repositories** covering open-access resolvers, multi-layer fetchers, preprint APIs, institutional library tools, and authorized publisher TDM SDKs.

> **Legal & Ethical Scope:** `get-this-paper` strictly uses legal, authorized scholarly access routes (Open Access repositories, preprint servers, official publisher TDM APIs, user-supplied university library proxies, and direct author requests). It does **not** include shadow libraries, unauthorized paywall bypasses, or credential sharing.

---

## What's Inside `get-this-paper/`

```text
get-this-paper/
├── README.md                            # This overview & CLI playbook
├── pyproject.toml                       # Zero-dependency Python 3.10+ package (`gtp` / `get-this-paper`)
├── data/
│   ├── GITHUB_ECOSYSTEM_GUIDE.md        # Categorized Markdown guide to 55 vetted GitHub repos + legal Route Ladder
│   ├── github_repos.json                # Live-collected structured JSON dataset (stars, license, language, mechanism, URL)
│   ├── github_repos.csv                 # Flat CSV export for spreadsheets & data analysis
│   └── legal_access_apis.json           # Reference specification for 11 legal OA / preprint / TDM / library APIs
├── scripts/
│   ├── refresh_github_data.py           # Re-queries GitHub via `gh api` to refresh stars, licenses, and timestamps
│   └── render_ecosystem_guide.py        # Rebuilds data/GITHUB_ECOSYSTEM_GUIDE.md directly from the JSON datasets
├── src/get_this_paper/                  # Legal multi-source CLI & Python resolver library
└── tests/                               # Offline unit & CLI test suite
```

---

## Quick Start

Requires **Python 3.10+** (pure standard library — zero mandatory third-party packages).

```bash
# Optional editable install (exposes `gtp` and `get-this-paper` commands)
pip install -e ./get-this-paper

# Or run directly from the repo root without installing:
PYTHONPATH=get-this-paper/src python3 -m get_this_paper --help
```

Check environment & live legal API reachability:

```bash
PYTHONPATH=get-this-paper/src python3 -m get_this_paper doctor --check-apis
```

---

## Core CLI Commands

### 1. Resolve a Single Paywalled DOI, arXiv ID, PMCID, or Paper Title

```bash
# Walk all legal OA / preprint APIs and show ranked legal routes
PYTHONPATH=get-this-paper/src python3 -m get_this_paper resolve 10.1038/nature14539 --verbose

# Download the highest-ranked verified legal OA PDF (verifies %PDF magic bytes & repository citation_pdf_url)
PYTHONPATH=get-this-paper/src python3 -m get_this_paper resolve 10.1038/nature14539 --download --download-dir ./pdfs

# Include your own university EZproxy link + save Markdown & JSON dossiers
PYTHONPATH=get-this-paper/src python3 -m get_this_paper resolve 10.1038/nature14539 \
  --ezproxy-prefix "https://ezproxy.your-university.edu/login?url=" \
  --save-md dossier.md \
  --save-json dossier.json
```

### 2. Batch-Resolve a `research-gap-finder` Topic (or a DOI List)

Directly enrich any `rgf` topic by legally finding and downloading free OA/preprint PDFs for papers that only had abstracts during `rgf scan`:

```bash
# Resolve papers missing full text in an `rgf` topic and download legal OA PDFs into topics/<slug>/papers/
PYTHONPATH=get-this-paper/src python3 -m get_this_paper batch \
  --rgf-topic topics/rag-hallucinations \
  --only-missing-pdf \
  --download \
  --output-json topics/rag-hallucinations/reports/oa-resolution.json

# Then re-run offline gap analysis with the newly acquired legal full texts:
rgf analyze rag-hallucinations
```

Or resolve a plain `.txt` (one DOI/title per line) or `.csv` (`doi,title,arxiv_id`) file:

```bash
PYTHONPATH=get-this-paper/src python3 -m get_this_paper batch \
  --input-file dois.txt \
  --download \
  --download-dir ./oa_pdfs \
  --output-json batch_report.json
```

### 3. Search & Filter the Curated GitHub Ecosystem Catalog

```bash
# Show Python multi-layer route-ladder fetchers
PYTHONPATH=get-this-paper/src python3 -m get_this_paper catalog \
  --category route_ladder_and_oa_fetchers \
  --language Python

# Search across all 55 vetted repositories for EZproxy or TDM tools
PYTHONPATH=get-this-paper/src python3 -m get_this_paper catalog -q ezproxy
PYTHONPATH=get-this-paper/src python3 -m get_this_paper catalog --category publisher_tdm_apis --json
```

Available catalog categories:
- `oa_resolvers_and_aggregators`
- `route_ladder_and_oa_fetchers`
- `preprint_and_scholarly_apis`
- `institutional_and_library_access`
- `publisher_tdm_apis`

---

## Optional Environment Variables

Everything works out of the box with zero API keys. Setting these optional variables improves rate limits and enables your own library links:

| Variable | Purpose |
| --- | --- |
| `UNPAYWALL_EMAIL` | Your contact email for Unpaywall v2 and the OpenAlex polite pool |
| `CORE_API_KEY` | Free API key from [core.ac.uk/services/api](https://core.ac.uk/services/api) (avoids unauthenticated HTTP 429) |
| `SEMANTIC_SCHOLAR_API_KEY` | Optional free key for dedicated Semantic Scholar Graph API quota |
| `EZPROXY_PREFIX` | Your own university's EZproxy prefix (e.g., `https://ezproxy.example.edu/login?url=`) |
| `OPENURL_BASE` | Your own university library's OpenURL / Interlibrary Loan resolver URL |
| `OA_BUTTON_API_KEY` | Optional key for custom/legacy Open Access Button endpoints |

---

## Legal Provider Chain (Default Order)

1. **`crossref`** — Authoritative DOI/title metadata enrichment, Creative Commons OA PDF detection, and publisher TDM endpoint hints.
2. **`unpaywall`** — Green/Gold/Hybrid/Bronze OA discovery (`best_oa_location` + all `oa_locations`).
3. **`openalex`** — Multi-location repository OA lookup across 250M+ works + arXiv/PMCID cross-enrichment.
4. **`europepmc`** — Biomedical OA full text (`?pdf=render` + JATS XML), strictly excluding subscription-only links.
5. **`semantic_scholar`** — `openAccessPdf` plus `ArXiv` / `PubMedCentral` / `ACL` identifier cross-linking.
6. **`arxiv`** — Direct arXiv ID resolution or author-verified title matching for legal preprints.
7. **`core`** — Institutional repository aggregator (200M+ full-text works via CORE API v3).
8. **`openaire`** — European and grant-funded OPEN repository deposits (HAL, Zenodo, national repositories).
9. **`doaj`** — Peer-reviewed Gold/Diamond Open Access journal verification.
10. **`open_access_button`** — Legacy OA.Works hook with graceful degradation (notes Nov 2025 InstantILL retirement).

---

## Running Tests & Refreshing GitHub Data

```bash
# Run the complete offline test suite
PYTHONPATH=get-this-paper/src python3 -m unittest discover -s get-this-paper/tests -v

# Refresh live star counts, licenses, and push dates from GitHub (requires `gh` CLI)
python3 get-this-paper/scripts/refresh_github_data.py
python3 get-this-paper/scripts/render_ecosystem_guide.py
```

Read the full categorized GitHub analysis in [`data/GITHUB_ECOSYSTEM_GUIDE.md`](data/GITHUB_ECOSYSTEM_GUIDE.md).
