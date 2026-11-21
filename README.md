# research-gap-finder (`rgf`)

A **private, zero-API-key Python CLI and structured collaborative workspace** built for **one purpose only**: discovering, clustering, and validating **research gaps** across academic topics and papers.

No generic paper summaries. No LLM API keys required. Every gap surfaced is backed by verbatim quotes, citations, section provenance, or corpus-level matrix counts.

## What Research Gaps It Detects (7 Categories)

| Code | Category | How It Works (Zero API Key) |
| --- | --- | --- |
| `GAP-LIM` | **Explicit Limitations** | Mines `Limitations`, `Threats to Validity`, `Discussion`, `Conclusion`, and abstracts while stripping `References` and suppressing solved-motivation claims (*"unlike prior work, we propose..."*). Clusters recurring limitations across papers. |
| `GAP-FUT` | **Deferred Future Work** | Extracts explicit future-work and next-step deferrals, rewarding multi-year persistence when independent papers keep deferring the same problem. |
| `GAP-OPN` | **Field-Wide Open Problems** | Detects explicit field-level gap signals (*"remains an open challenge"*, *"no consensus"*, *"largely unexplored"*, *"paucity of evidence"*). |
| `GAP-MAT` | **Method x Context Blind Spots** | Builds a cross-disciplinary coverage matrix (combining built-in lexicons, named dataset/benchmark mining, and per-topic `custom_methods` / `custom_contexts`) and flags high-support **0-coverage intersections** plus setting imbalances (e.g., synthetic vs. real-world). |
| `GAP-CON` | **Cross-Paper Contradictions** | Detects explicit literature conflict statements AND cross-paper positive-vs-negative outcome claim clashes with high TF-IDF term overlap. |
| `GAP-EVL` | **Evaluation & Reproducibility Gaps** | Audits open code/data artifacts, statistical significance reporting, ablation/sensitivity checks, failure-mode analysis, external validation, and benchmark monoculture (scoped conservatively when only abstracts are available). |
| `GAP-TMP` | **Temporal & Frontier Gaps** | Flags stalled sub-themes (absent in recent years), nascent under-benchmarked frontiers, and aging citation anchors needing modern replication. |
| `GAP-XTP` | **Cross-Topic Bridge Gaps** | Compares 2+ topics via `rgf compare` to find unidirectional method transfers, shared unresolved bottlenecks, and evaluation rigor asymmetries. |

## Quick Start

Requires **Python 3.10+** (pure standard library — zero mandatory third-party packages). For PDF extraction, it automatically uses `pypdf` if installed or falls back to Poppler's `pdftotext`.

```bash
# Recommended: editable install in a local virtual environment (gives you the `rgf` command)
uv venv && source .venv/bin/activate && uv pip install -e .

# Or with standard Python venv + optional pypdf support
python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[pdf]"

# Verify environment, PDF backend, and free academic APIs
rgf doctor --check-apis
```

You can also run directly without installing via:

```bash
PYTHONPATH=src python3 -m research_gap_finder --help
```

## Core Commands

```bash
# 1. One-shot scan: create topic, fetch OpenAlex + arXiv + Crossref, download 5 OA PDFs, generate gap report
rgf scan rag-hallucinations \
  --name "RAG Hallucination Mitigation" \
  --query "retrieval augmented generation hallucination" \
  --year-from 2022 \
  --limit 15 \
  --download-pdfs 5

# 2. Add specific papers by DOI or arXiv ID (with optional full PDF download)
rgf add rag-hallucinations --arxiv 2312.10997 --doi 10.1145/3626772.3657834 --download-pdf

# 3. Drop your own local PDFs, .txt, .md, .bib, or .json papers into topics/<slug>/papers/, then analyze
rgf analyze rag-hallucinations

# 4. Compare two or more topics for cross-topic bridge gaps
rgf compare rag-hallucinations clinical-nlp

# 5. List all tracked topics and surfaced gap counts
rgf list
```

## Free Academic Sources (Zero API Key)
- **OpenAlex** (`openalex`) — multi-disciplinary (250M+ works, inverted-index abstracts, concepts, open-access PDF links).
- **arXiv** (`arxiv`) — preprints across CS, physics, math, q-bio, econ, stats with direct PDF URLs.
- **Crossref** (`crossref`) — multi-disciplinary DOIs and publisher metadata.
- **Europe PMC** (`europepmc`, optional via `--sources`) — biomedical and life sciences.
- **Semantic Scholar** (`s2`, optional via `--sources`) — supported with graceful HTTP 429 handling.

## Repository Layout

```text
research-gap-finder/
├── src/research_gap_finder/   # CLI, academic API clients, PDF/section parsers, 7 gap analyzers, Markdown/JSON renderers
├── get-this-paper/            # Companion legal OA/preprint/library-access CLI (`gtp`) + curated 55-repo GitHub dataset
├── topics/                    # One structured folder per topic (topic.json, papers/, fetched/, reports/)
├── comparisons/               # Cross-topic bridge gap reports (`rgf compare`)
├── scripts/quick_scan.sh      # Convenience one-liner scanner
├── tests/                     # Automated unit & end-to-end test suite
└── WORKFLOW.md                # Collaborative playbook for hunting and verifying gaps
```

See [`get-this-paper/README.md`](get-this-paper/README.md) and [`get-this-paper/data/GITHUB_ECOSYSTEM_GUIDE.md`](get-this-paper/data/GITHUB_ECOSYSTEM_GUIDE.md) for legally resolving paywalled DOIs via Open Access resolvers, preprints, publisher TDM APIs, university proxies, and author requests.

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=get-this-paper/src python3 -m unittest discover -s get-this-paper/tests -v
```
