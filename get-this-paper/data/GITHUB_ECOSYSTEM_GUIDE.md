# Legal Academic Paper Access: Curated GitHub Ecosystem Guide

> **Dataset snapshot:** `2026-11-21T21:57:45Z` | **Verified repositories:** `55` | **Source datasets:** [`github_repos.json`](github_repos.json), [`github_repos.csv`](github_repos.csv), [`legal_access_apis.json`](legal_access_apis.json)

## Scope & Legal Access Policy

Strictly legal and authorized scholarly paper access methods only: Green/Gold/Hybrid/Bronze Open Access resolvers, preprint & institutional repositories, authorized institutional library proxies/SSO, official publisher TDM APIs, and reference managers / author-request workflows. Excludes shadow libraries and unauthorized paywall-bypass tools.

Every repository listed below was verified live via the GitHub API (`gh api`) and audited to confirm it relies exclusively on legal Open Access repositories, preprint servers, official publisher TDM APIs, reference-manager workflows, or the user's own institutional library credentials. Shadow libraries and unauthorized paywall-bypass tools are intentionally excluded.

## The Legal 'Route Ladder' for Paywalled Papers

Across active GitHub tooling (notably [`drpwchen/paper-fetch`](https://github.com/drpwchen/paper-fetch), [`fermionoid/paper-fetcher`](https://github.com/fermionoid/paper-fetcher), [`Scriptbash/Wispar`](https://github.com/Scriptbash/Wispar), and [`JabRef/jabref`](https://github.com/JabRef/jabref)), the consensus legal workflow is a cascading route ladder:

```text
Input (DOI / arXiv ID / PMCID / Title)
  ├─ Step 1: Metadata & Identifier Normalization (Crossref + OpenAlex + Semantic Scholar)
  │            -> resolves authoritative title, authors, publisher, DOI, ArXiv ID, PMCID, ACL ID
  ├─ Step 2: Legal Open-Access & Repository Resolvers (Zero Subscription Needed)
  │            -> Unpaywall (Green/Gold/Hybrid/Bronze OA & AAMs)
  │            -> OpenAlex (`best_oa_location` + all repository `locations`)
  │            -> Europe PMC / PubMed Central (`?pdf=render` + JATS XML)
  │            -> Semantic Scholar (`openAccessPdf` + ACL Anthology / ArXiv cross-links)
  │            -> arXiv (direct ID or high-similarity title match for CS/Physics/Math preprints)
  │            -> CORE v3 & OpenAIRE Graph (200M+ university/funder repository deposits)
  │            -> DOAJ (verified Gold/Diamond OA journals)
  │            -> OA repository landing pages (`<meta name="citation_pdf_url">`)
  ├─ Step 3: Official Publisher TDM APIs (Free Registration + Institutional Entitlement)
  │            -> Springer Nature API / Elsevier ScienceDirect API / Wiley TDM API / Crossref TDM
  ├─ Step 4: Your Own Institutional Library Access (Authorized Subscribers Only)
  │            -> University EZproxy prefix, SeamlessAccess / OpenAthens / Shibboleth SSO,
  │               or Library OpenURL + Interlibrary Loan (ILL)
  └─ Step 5: Direct Author Request
               -> Polite email to the corresponding author requesting a personal copy or AAM
                  (permitted under nearly all publisher author-rights agreements)
```

> **Ecosystem Note (OA.Works / Open Access Button):** During live verification, [`oaworks/instantill-tombstone`](https://github.com/oaworks/instantill-tombstone) confirmed that OA.Works retired InstantILL in November 2025, and legacy Open Access Button API endpoints frequently return HTTP 410/502. `get-this-paper` keeps an optional `open_access_button` hook that degrades gracefully while relying primarily on active, live-verified APIs (Unpaywall, OpenAlex, Europe PMC, Semantic Scholar, arXiv, CORE, OpenAIRE, DOAJ, Crossref) and local author-request email generation.

## Quick Comparison of Legal APIs

| API | Tier | Auth / Key | Version Coverage | Docs |
| --- | --- | --- | --- | --- |
| **Unpaywall REST API v2** (`unpaywall`) | `open_access_resolver` | Free email query parameter (no API key required) | publishedVersion, acceptedVersion, submittedVersion | https://unpaywall.org/products/api |
| **OpenAlex Works API** (`openalex`) | `open_access_resolver` | None required (mailto parameter enters faster polite pool) | publishedVersion, acceptedVersion, submittedVersion | https://docs.openalex.org/ |
| **Europe PMC REST API** (`europepmc`) | `biomedical_repository` | None | publishedVersion, acceptedVersion, submittedVersion | https://europepmc.org/RestfulWebService |
| **Semantic Scholar Academic Graph API** (`semantic_scholar`) | `scholarly_graph_and_oa` | Optional `x-api-key` header via SEMANTIC_SCHOLAR_API_KEY env var | publishedVersion, acceptedVersion, submittedVersion | https://api.semanticscholar.org/api-docs/graph |
| **arXiv Atom Export API** (`arxiv`) | `preprint_server` | None | submittedVersion, acceptedVersion | https://info.arxiv.org/help/api/index.html |
| **CORE API v3** (`core`) | `repository_aggregator` | Free Bearer token via CORE_API_KEY strongly recommended (unauthenticated requests are heavily rate-limited) | acceptedVersion, submittedVersion, publishedVersion | https://api.core.ac.uk/docs/v3 |
| **OpenAIRE Graph API v1** (`openaire`) | `repository_aggregator` | None for public search | publishedVersion, acceptedVersion, submittedVersion | https://graph.openaire.eu/docs/apis/graph-api/ |
| **DOAJ Search API** (`doaj`) | `gold_oa_directory` | None | publishedVersion | https://doaj.org/api/docs |
| **Crossref REST API** (`crossref`) | `metadata_and_tdm_links` | None (User-Agent with mailto enters polite pool) | publishedVersion | https://api.crossref.org/swagger-ui/index.html |
| **Open Access Button / OA.Works (Legacy / Sunsetted Note)** (`open_access_button`) | `oa_and_author_request` | Optional OA_BUTTON_API_KEY | acceptedVersion, publishedVersion, submittedVersion | https://oa.works/ |
| **Authorized Publisher TDM APIs & University Library Proxies** (`publisher_tdm_and_institutional`) | `authorized_subscription_access` | User's own university credentials or personal publisher TDM API key | publishedVersion | https://seamlessaccess.org/ |

## Categorized GitHub Repository Catalog

### 1. Open-Access Resolvers & Aggregators (Green / Gold / Hybrid / Bronze OA)

These projects index publisher OA journals, PubMed Central, and thousands of university institutional repositories to locate legal free copies — including Author Accepted Manuscripts (AAMs) — for DOIs that show a paywall on the publisher's site.

| Repository | Stars | Lang | License | Status | Last Push | Access Mechanism & How It Helps |
| --- | ---: | --- | --- | --- | --- | --- |
| [ourresearch/unpaywall-extension](https://github.com/ourresearch/unpaywall-extension) | 536 | JavaScript | MIT | Active | 2025-01-02 | **Browser extension (Chrome/Firefox) OA overlay** — Automatically displays a green tab on paywalled journal pages whenever a legal free OA copy exists in an institutional repository, PMC, or preprint server. |
| [J535D165/pyalex](https://github.com/J535D165/pyalex) | 433 | Python | MIT | Active | 2026-10-05 | **Python client for OpenAlex API** — Clean Python interface for querying works by DOI/title and extracting `best_oa_location` and all `locations` PDF URLs. *(Auth: None (email recommended for polite pool))* |
| [ourresearch/oadoi](https://github.com/ourresearch/oadoi) | 406 | Python | MIT | Active | 2026-10-26 | **Green/Gold/Hybrid/Bronze OA DOI resolver backend (Unpaywall)** — Powers api.unpaywall.org/v2/<doi>, indexing 50,000+ journals and repositories to surface legal OA PDFs and Author Accepted Manuscripts (AAMs) for paywalled DOIs. *(Auth: Email parameter (free))* |
| [internetarchive/fatcat](https://github.com/internetarchive/fatcat) | 122 | Python | NOASSERTION | Active | 2024-07-31 | **Versioned scholarly metadata & preservation catalog** — Tracks long-term archival OA copies preserved in the Internet Archive, institutional repositories, and Wayback snapshots of OA works. |
| [internetarchive/fatcat-scholar](https://github.com/internetarchive/fatcat-scholar) | 86 | Python | NOASSERTION | Active | 2024-08-02 | **Internet Archive Scholar full-text OA search engine** — Provides full-text search and legal archival access to millions of preserved open-access and public-domain research papers. |
| [DOAJ/doaj](https://github.com/DOAJ/doaj) | 67 | Python | Apache-2.0 | Active | 2026-11-20 | **Directory of Open Access Journals platform & API** — Authoritative index of peer-reviewed Gold OA journals with direct full-text URLs and Creative Commons license metadata. *(Auth: None for search/article lookup)* |
| [ropensci/roadoi](https://github.com/ropensci/roadoi) | 67 | R | NOASSERTION | Active | 2024-09-26 | **R client for Unpaywall API** — Batch-checks DOI lists from R to retrieve legal open-access URLs, version types (published/accepted/submitted), and repository provenance. *(Auth: Email parameter (free))* |
| [oaworks/plugin](https://github.com/oaworks/plugin) | 48 | JavaScript | MIT | Active | 2024-10-08 | **Open Access Button browser extension (legacy/community)** — Pioneered combining OA repository lookup with direct polite requests to authors; note OA.Works sunsetted InstantILL in Nov 2025. |
| [ourresearch/openalex-elastic-api](https://github.com/ourresearch/openalex-elastic-api) | 43 | Python | MIT | Active | 2026-11-21 | **Open scholarly catalog API backend (250M+ works)** — Indexes primary and alternate OA locations (repositories, preprints, publisher OA) across 250M+ scholarly works with zero paywall. *(Auth: None (polite mailto recommended))* |
| [ourresearch/openalex-walden](https://github.com/ourresearch/openalex-walden) | 28 | Python | MIT | Active | 2026-11-21 | **OpenAlex scholarly metadata & OA ingestion pipeline** — Documents how OpenAlex harvests and links OA locations, DOIs, Crossref records, and repository full texts. |
| [openaire/iis](https://github.com/openaire/iis) | 27 | Java | Apache-2.0 | Active | 2026-11-17 | **OpenAIRE Graph & European repository aggregation** — Connects paywalled DOIs to funded open-access repository deposits across European and international repositories (Zenodo, HAL, institutional repos). *(Auth: None for public Graph API)* |
| [oacore/reader](https://github.com/oacore/reader) | 21 | JavaScript | MIT | Active | 2026-09-25 | **Academic PDF reader integrated with CORE** — Open-source web PDF viewer tailored for reading and linking CORE open-access scholarly manuscripts. |
| [otzbergnet/libHelper](https://github.com/otzbergnet/libHelper) | 9 | Swift | — | Active | 2023-07-28 | **macOS Safari extension (Open Access Helper)** — Combines Unpaywall/CORE OA lookup with optional user-configured institutional EZproxy / OpenURL resolver links. *(Auth: None (optional institutional proxy config))* |
| [oaworks/oa-report](https://github.com/oaworks/oa-report) | 6 | JavaScript | MIT | Active | 2026-11-20 | **OA compliance & availability tracking tool** — Tracks open-access availability and funder-mandated repository deposits across scholarly outputs. |
| [otzbergnet/oaHelperiOS](https://github.com/otzbergnet/oaHelperiOS) | 6 | Swift | — | Active | 2021-09-05 | **iOS Safari extension (Open Access Helper)** — Finds legal OA versions of paywalled articles on iOS and routes subscribed content through the user's own library proxy. *(Auth: None (optional institutional proxy config))* |
| [oacore/pyoacore](https://github.com/oacore/pyoacore) | 5 | Python | MIT | Active | 2026-08-08 | **Python client for CORE API (global OA repository aggregator)** — Searches CORE's index of 200M+ open-access papers harvested directly from university institutional repositories worldwide. *(Auth: Free CORE API key recommended)* |

### 2. Multi-Layer Route-Ladder Fetchers & Legal OA Harvesters

End-to-end CLI tools, libraries, apps, and MCP servers that implement the legal 'route ladder' pattern: Open Access resolvers first -> official publisher TDM APIs -> the user's own authenticated institutional library proxy -> metadata / ILL fallback.

| Repository | Stars | Lang | License | Status | Last Push | Access Mechanism & How It Helps |
| --- | ---: | --- | --- | --- | --- | --- |
| [Future-House/paper-qa](https://github.com/Future-House/paper-qa) | 9,633 | Python | Apache-2.0 | Active | 2026-11-16 | **Scientific literature QA with OA retrieval integrations** — Demonstrates combining scholarly search APIs with local PDF corpora and legal open-access full-text ingestion. *(Auth: LLM API key + optional S2/Crossref keys)* |
| [jannisborn/paperscraper](https://github.com/jannisborn/paperscraper) | 547 | Python | MIT | Active | 2026-10-14 | **Bibliometrics & OA PDF fetcher (PubMed, arXiv, bioRxiv, medRxiv, chemRxiv)** — Queries preprint servers and PubMed, with dedicated helpers for fetching legal full-text PDFs from OA sources and authorized TDM endpoints. *(Auth: None (optional Elsevier/Wiley TDM keys))* |
| [jonatasgrosman/findpapers](https://github.com/jonatasgrosman/findpapers) | 426 | Python | MIT | Active | 2026-08-18 | **Multi-database scholarly search & OA PDF downloader** — Unified Python library searching arXiv, bioRxiv, medRxiv, PubMed, IEEE, Scopus, and OpenAlex with structured download workflows. *(Auth: Optional API keys for IEEE/Scopus/PubMed)* |
| [ropensci-archive/fulltext](https://github.com/ropensci-archive/fulltext) | 271 | R | NOASSERTION | Archived | 2022-09-09 | **R full-text retrieval across OA & authorized publisher APIs (archived reference)** — Well-documented R reference design for multi-source scholarly full-text discovery across Crossref, PLOS, BMC, arXiv, bioRxiv, and Elsevier. *(Auth: Optional publisher TDM keys)* |
| [Scriptbash/Wispar](https://github.com/Scriptbash/Wispar) | 227 | Dart | GPL-3.0 | Active | 2026-11-21 | **Cross-platform journal reader combining Unpaywall + User EZproxy** — Mobile/desktop research app using Crossref & OpenAlex for discovery, Unpaywall for legal OA copies, and user-configured EZproxy for subscribed journals. *(Auth: None (optional institutional EZproxy))* |
| [drpwchen/paper-fetch](https://github.com/drpwchen/paper-fetch) | 66 | Python | MIT | Active | 2026-11-21 | **Multi-layer legal route ladder: OA -> Publisher TDM APIs -> User Library Proxy** — Reference architecture for strictly legal DOI-to-PDF resolution: checks Unpaywall, S2, PMC/Europe PMC, repository citation_pdf_url, official publisher TDM APIs, and user's own EZproxy. *(Auth: Email for Unpaywall; optional TDM keys & own library account)* |
| [kermitt2/article_dataset_builder](https://github.com/kermitt2/article_dataset_builder) | 62 | Python | Apache-2.0 | Active | 2024-05-03 | **Fault-tolerant batch Open Access PDF harvester & XML ingester** — Harvests large collections of legal OA PDFs from DOI/PMID/PMCID lists via Unpaywall, PMC, and institutional repositories while respecting fair use. |
| [kermitt2/biblio_glutton_harvester](https://github.com/kermitt2/biblio_glutton_harvester) | 42 | Python | Apache-2.0 | Active | 2024-05-03 | **Unpaywall-backed OA PDF/XML harvester** — Batch-downloads open-access PDFs and JATS XML full text using the Unpaywall dataset and PubMed Central. |
| [fermionoid/paper-fetcher](https://github.com/fermionoid/paper-fetcher) | 41 | Python | MIT | Active | 2026-06-12 | **3-layer CLI & MCP server: OA (Unpaywall/arXiv) -> User EZproxy -> S2 metadata** — Fetches full-text papers legally by trying Unpaywall and arXiv first, then falling back to the user's own authenticated university EZproxy session. *(Auth: Optional user university EZproxy login)* |

### 3. Preprint Servers, Biomedical Full-Text & Scholarly Graph APIs

Clients and platforms for arXiv, bioRxiv/medRxiv, Semantic Scholar, Crossref, PubMed/PMC, Zenodo, and OSF Preprints. Matching a paywalled journal/conference paper to its legal preprint or PMC deposit frequently recovers the full manuscript legally.

| Repository | Stars | Lang | License | Status | Last Push | Access Mechanism & How It Helps |
| --- | ---: | --- | --- | --- | --- | --- |
| [blazickjp/arxiv-mcp-server](https://github.com/blazickjp/arxiv-mcp-server) | 3,293 | Python | Apache-2.0 | Active | 2026-11-14 | **Local MCP server for arXiv search & full-text/LaTeX reading** — Gives AI coding/research workflows structured search, download, and full-text access to arXiv preprints. |
| [lukasschwab/arxiv.py](https://github.com/lukasschwab/arxiv.py) | 1,566 | Python | MIT | Active | 2026-11-14 | **Python wrapper for arXiv API** — Finds free legal preprint versions of paywalled CS, physics, math, economics, and statistics papers by title, author, or arXiv ID. |
| [CrossRef/rest-api-doc](https://github.com/CrossRef/rest-api-doc) | 806 | — | NOASSERTION | Active | 2024-09-25 | **Official Crossref REST API & TDM link documentation** — Documents how to inspect publisher-supplied `license` and `link` (`intended-application: text-mining`) fields on any DOI. *(Auth: None (polite mailto header recommended))* |
| [CenterForOpenScience/osf.io](https://github.com/CenterForOpenScience/osf.io) | 732 | Python | Apache-2.0 | Active | 2026-11-20 | **OSF Preprints & open repository platform (PsyArXiv, SocArXiv, etc.)** — Aggregates legal preprints and author manuscripts across 20+ community preprint servers via the OSF API. *(Auth: None for public API)* |
| [danielnsilva/semanticscholar](https://github.com/danielnsilva/semanticscholar) | 484 | Python | MIT | Active | 2026-08-01 | **Python client for Semantic Scholar Academic Graph API** — Resolves DOIs/titles to `openAccessPdf` links and cross-links external IDs (ArXiv, PubMedCentral, ACL, DBLP) to uncover free legal copies. *(Auth: Optional free API key for higher rate limits)* |
| [zenodo/zenodo-rdm](https://github.com/zenodo/zenodo-rdm) | 360 | Python | GPL-3.0 | Active | 2026-11-19 | **Open-access repository platform (CERN / InvenioRDM)** — Hosts legal open-access papers, preprints, postprints, and companion datasets with public REST APIs. *(Auth: None for public search/download)* |
| [fabiobatalha/crossrefapi](https://github.com/fabiobatalha/crossrefapi) | 347 | Python | BSD-2-Clause | Active | 2026-11-17 | **Python wrapper for Crossref Works API** — Lightweight Python interface for resolving DOI metadata, author lists, and full-text links from Crossref. *(Auth: None (polite etiquette supported))* |
| [sckott/habanero](https://github.com/sckott/habanero) | 253 | Python | MIT | Active | 2026-11-20 | **Python client for Crossref API & DOI content negotiation** — Resolves DOI metadata, extracts official publisher OA/TDM links, and retrieves BibTeX/CSL-JSON records. *(Auth: None (mailto recommended))* |
| [ropensci/rcrossref](https://github.com/ropensci/rcrossref) | 181 | R | NOASSERTION | Active | 2025-08-22 | **R client for Crossref APIs & TDM links** — Provides `cr_ft_links()` and DOI resolution utilities in R for locating publisher full-text and OA links. |
| [cyanheads/pubmed-mcp-server](https://github.com/cyanheads/pubmed-mcp-server) | 169 | TypeScript | Apache-2.0 | Active | 2026-11-21 | **MCP server for PubMed, Europe PMC & Unpaywall full-text retrieval** — Chains PubMed/Europe PMC full-text XML & PDF discovery with Unpaywall legal OA lookup for biomedical literature. *(Auth: Optional NCBI API key / Unpaywall email)* |
| [metapub/metapub](https://github.com/metapub/metapub) | 160 | Python | Apache-2.0 | Active | 2026-09-28 | **Python NCBI E-utilities & PubMed/PMC full-text toolkit** — Converts DOIs/PMIDs to PMCIDs via NCBI services and locates free full-text articles in PubMed Central and publisher OA endpoints. *(Auth: Optional free NCBI API key)* |
| [nicholasmfraser/rbiorxiv](https://github.com/nicholasmfraser/rbiorxiv) | 16 | R | NOASSERTION | Active | 2021-05-18 | **R client for bioRxiv & medRxiv API** — Queries bioRxiv/medRxiv metadata and `pubs` endpoints that link published journal DOIs back to open preprints. |
| [jacquerie/biorxiv-cli](https://github.com/jacquerie/biorxiv-cli) | 11 | Python | MIT | Active | 2021-08-18 | **Python CLI & wrapper for bioRxiv/medRxiv API** — Matches published biomedical/clinical DOIs to their free legal bioRxiv/medRxiv preprint versions via the official API. |

### 4. Authorized Institutional Library Access, Federated SSO & Reference Managers

Tools that help researchers who belong to a university, hospital, or public/research library use their own legitimate subscription entitlements (SeamlessAccess/Shibboleth, EZproxy, OpenURL/ILL, Zotero, JabRef) without credential sharing or paywall bypass.

| Repository | Stars | Lang | License | Status | Last Push | Access Mechanism & How It Helps |
| --- | ---: | --- | --- | --- | --- | --- |
| [zotero/zotero](https://github.com/zotero/zotero) | 16,005 | JavaScript | NOASSERTION | Active | 2026-11-21 | **Open-source reference manager with built-in Unpaywall OA PDF lookup & institutional proxy redirection** — Automatically locates legal OA PDFs via Unpaywall/repositories ('Find Available PDF') and transparently remembers your institutional library proxies. *(Auth: None (optional university proxy))* |
| [JabRef/jabref](https://github.com/JabRef/jabref) | 4,907 | Java | MIT | Active | 2026-11-21 | **Open-source BibTeX manager with legal multi-source full-text fetchers** — Implements modular Java full-text fetchers for Unpaywall, arXiv, DOAJ, OpenAlex, PMC, IEEE, Springer, and institutional OpenURL resolvers. *(Auth: None (optional institutional OpenURL / TDM keys))* |
| [zotero/translators](https://github.com/zotero/translators) | 1,743 | JavaScript | — | Active | 2026-11-17 | **Site translators for 600+ publisher & repository sites** — Shows exact metadata and legal PDF link extraction rules across publisher pages, institutional repositories, and preprint servers. |
| [tom5760/chrome-ezproxy](https://github.com/tom5760/chrome-ezproxy) | 50 | JavaScript | GPL-3.0 | Active | 2024-01-15 | **Browser extension for one-click university EZproxy redirect** — Rewrites a paywalled publisher URL through your own university's EZproxy prefix so you can access journals your library already subscribes to. *(Auth: User's university library credentials)* |
| [Xevos117/mcp-zotero](https://github.com/Xevos117/mcp-zotero) | 42 | TypeScript | NOASSERTION | Active | 2026-11-11 | **MCP server for Zotero library management & OA PDF lookup** — Bridges DOI resolution, Open Access PDF discovery, and a researcher's existing Zotero PDF library. *(Auth: Local Zotero / Zotero API key)* |
| [kent-state-university-libraries/oclc-ezproxy-database-stanzas](https://github.com/kent-state-university-libraries/oclc-ezproxy-database-stanzas) | 38 | — | — | Active | 2026-11-20 | **Structured publisher EZproxy configuration stanzas** — Machine-readable catalog of how major academic publishers integrate with institutional EZproxy authentication. |
| [ourresearch/get-unsub](https://github.com/ourresearch/get-unsub) | 28 | Vue | MIT | Active | 2026-11-18 | **Library subscription & OA/ILL fulfillment analytics (Unsub)** — Models how much of a paywalled publisher catalog is already legally accessible via Green/Gold OA and Interlibrary Loan (ILL). *(Auth: None for open source code)* |
| [tom5760/ezproxy-db](https://github.com/tom5760/ezproxy-db) | 28 | CSS | CC-BY-SA-4.0 | Active | 2026-11-13 | **Community-maintained database of university EZproxy URLs** — Helps researchers quickly look up their own institution's official EZproxy prefix URL for library access. *(Auth: None (public directory))* |
| [TheIdentitySelector/thiss-js](https://github.com/TheIdentitySelector/thiss-js) | 22 | JavaScript | NOASSERTION | Active | 2026-11-19 | **SeamlessAccess federated institutional SSO selector (SAML/Shibboleth)** — Open-source core of SeamlessAccess, letting researchers sign in seamlessly via their university/library subscription on publisher platforms. *(Auth: User's institutional affiliation credentials)* |
| [ajspadial-science/canciella](https://github.com/ajspadial-science/canciella) | 14 | Cucumber | GPL-3.0 | Active | 2017-01-25 | **Open-source institutional library proxy alternative to EZproxy** — Free-software proxy infrastructure enabling libraries to provide remote authenticated access to subscribed journals. *(Auth: Institutional deployment)* |

### 5. Authorized Publisher Text & Data Mining (TDM) & Official OA APIs

Official publisher SDKs and community wrappers for programmatic full-text access via authorized API keys and institutional TDM entitlements (Springer Nature, Elsevier ScienceDirect, Wiley TDM, Crossref TDM).

| Repository | Stars | Lang | License | Status | Last Push | Access Mechanism & How It Helps |
| --- | ---: | --- | --- | --- | --- | --- |
| [pybliometrics-dev/pybliometrics](https://github.com/pybliometrics-dev/pybliometrics) | 508 | Python | NOASSERTION | Active | 2026-11-10 | **Python wrapper for Elsevier Scopus & ScienceDirect APIs** — Standard academic library for authorized ScienceDirect full-text retrieval and Scopus bibliometrics on institutional networks. *(Auth: Elsevier API key (+ institutional token for subscribed full text))* |
| [ElsevierDev/elsapy](https://github.com/ElsevierDev/elsapy) | 432 | Python | BSD-3-Clause | Archived | 2022-11-09 | **Official Elsevier ScienceDirect/Scopus Python SDK (archived reference)** — Reference implementation for Elsevier's official ScienceDirect Full-Text API (XML/text) for entitled researchers. *(Auth: Elsevier API key (+ institutional token))* |
| [nils-herrmann/sprynger](https://github.com/nils-herrmann/sprynger) | 31 | Python | MIT | Active | 2026-09-22 | **Modern Python wrapper for Springer Nature APIs** — Ergonomic Python access to Springer Nature Metadata, Open Access, and authorized TDM endpoints. *(Auth: Springer Nature API key)* |
| [ropensci-archive/crminer](https://github.com/ropensci-archive/crminer) | 17 | R | NOASSERTION | Archived | 2022-05-10 | **Crossref TDM full-text client in R (archived reference)** — Demonstrates how Crossref TDM full-text link headers work with authorized publisher TDM tokens. *(Auth: Publisher TDM click-through / API tokens where required)* |
| [omidcodes/wiley-open-access-pdf-downloader](https://github.com/omidcodes/wiley-open-access-pdf-downloader) | 10 | Python | MIT | Active | 2025-11-03 | **Wiley Online Library SRU Open-Access PDF downloader** — Queries Wiley's public SRU endpoint, strictly filters to Open Access articles, and downloads their legal PDFs. *(Auth: None (Open Access articles only))* |
| [springernature/springernature_api_client](https://github.com/springernature/springernature_api_client) | 9 | Python | MIT | Active | 2026-11-17 | **Official Springer Nature Python API client (Metadata, OA & TDM)** — Official programmatic access to Springer Nature Open Access full text (JATS XML) and authorized institutional TDM full text. *(Auth: Free Springer Nature API key (TDM key for subscribed full text))* |
| [repub/Wiley-TDM-Examples](https://github.com/repub/Wiley-TDM-Examples) | 4 | Python | MIT | Active | 2021-11-01 | **Official-pattern examples for Wiley TDM & Crossref APIs** — Shows how researchers with institutional subscriptions register a Wiley TDM token (`Wiley-TDM-Client-Token`) to legally download PDFs by DOI. *(Auth: Wiley TDM client token (free registration for non-commercial TDM))* |

## Refreshing This Dataset

Re-run the collector anytime using your authenticated `gh` CLI to pull fresh star counts, licenses, and push timestamps:

```bash
python3 get-this-paper/scripts/refresh_github_data.py
python3 get-this-paper/scripts/render_ecosystem_guide.py
```
