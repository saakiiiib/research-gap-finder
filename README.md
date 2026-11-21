# research-gap-finder (`rgf`)

A **general-purpose, zero-API-key Python CLI and structured collaborative workspace** built for **discovering, verifying, and tracking research gaps** across academic topics and papers.

No paid APIs. No mandatory API keys. Every surfaced gap and overlap audit clearly separates **confirmed search facts** from **interpretations and evidence limitations**, distinguishes **full-text** from **abstract-only** findings, and classifies gaps honestly as **`Already addressed`**, **`Partially addressed`**, **`Potentially open`**, or **`Unverified`**.

---

## Core Design Principles (`v0.3.0`)

1. **General Academic Core + Optional Domain Profiles:** Core analyzers are discipline-agnostic. Field-specific terminology, chemical-formula synonyms, and domain rigor checks live in optional profiles under `profiles/` (e.g., `--profile photovoltaics`).
2. **No Arbitrary Novelty Scores:** `rgf` never assigns arbitrary scores like `97/100` or labels a topic "100% novel" or "guaranteed Q1." Instead, `rgf novelty` separates **Novelty (overlap signal)**, **Importance**, **Feasibility**, and **Evidence Confidence**.
3. **Used vs. Merely Mentioned Screening:** Distinguishes methods/contexts actively used in a paper (`title`, `abstract`, `methodology`, `experiments`, `results`, `conclusion`) from background mentions (`introduction`, `related_work`, prior-work sentences) and ignores `references`.
4. **Already-Solved Temporal Check:** Cross-checks older explicit limitations against newer papers in the same corpus that explicitly report resolving them.
5. **Reproducible Search Provenance:** Logs UTC timestamps, queries, filters (`--year-from`, `--year-to`, `--doc-types`, `--exclude`), per-source successes/failures, and full-text vs. abstract-only counts in `topics/<slug>/fetched/search-log.json`.

---

## Research Gap Categories Detected

| Code | Category | How It Works (Zero API Key) |
| --- | --- | --- |
| `GAP-LIM` | **Explicit Limitations** | Mines `Limitations`, `Threats to Validity`, `Discussion`, `Conclusion`, and abstracts while stripping `References`, suppressing motivation claims, and checking newer papers for potential resolutions. |
| `GAP-FUT` | **Deferred Future Work** | Extracts explicit future-work deferrals and flags multi-year persistence across independent papers. |
| `GAP-OPN` | **Field-Wide Open Problems** | Detects explicit field-level gap statements (*"remains an open challenge"*, *"no consensus"*, *"paucity of evidence"*). |
| `GAP-MAT` | **Coverage Matrix Unobserved Cells** | Builds a usage-filtered Method × Context coverage matrix (supporting `'Label: alias1 \| alias2'` synonyms and Unicode scientific normalization). Flags 0-hit cells honestly as `Unverified` leads requiring broader verification. |
| `GAP-CON` | **Cross-Paper Contradictions** | Detects explicit literature disagreements and cross-paper positive-vs-negative outcome claim clashes. |
| `GAP-EVL` | **Evaluation & Reproducibility Gaps** | Audits open artifacts, statistical uncertainty, ablations, leakage-controlled cross-validation, failure analysis, and benchmark monoculture (scoped explicitly to full-text vs. abstract-only coverage). |
| `GAP-TMP` | **Temporal & Frontier Gaps** | Flags stalled sub-themes, nascent frontiers, and aging foundational anchors. |
| `GAP-XTP` | **Cross-Topic Bridge Gaps** | Compares 2+ topics via `rgf compare` for method-transfer leads, shared bottlenecks, and rigor asymmetries. |

---

## Quick Start

Requires **Python 3.10+** (pure Python standard library — zero mandatory third-party packages). For PDF extraction, `rgf` uses `pypdf` if installed or falls back automatically to Poppler's `pdftotext`.

```bash
# Editable install in a virtual environment
python3 -m venv .venv && source .venv/bin/activate && pip install -e .

# Or run directly from source
PYTHONPATH=src python3 -m research_gap_finder --help

# Verify environment, PDF backend, profiles, and free academic APIs
rgf doctor --check-apis
rgf profiles
```

## Core Commands

```bash
# 1. Multi-query scan with pagination, doc-type filtering, OA PDF downloads, and optional profile
rgf scan my-topic \
  --name "My Research Topic" \
  --query "primary search query" \
  --query "synonym search query" \
  --year-from 2021 \
  --doc-types article,preprint \
  --limit 25 \
  --download-pdfs 5 \
  --profile photovoltaics

# 2. Add specific papers by DOI or arXiv ID (with optional OA PDF download)
rgf add my-topic --arxiv 2312.10997 --doi 10.1038/s41467-022-31016-w --download-pdf

# 3. Analyze local PDFs / .txt / .md / .bib / .json in topics/<slug>/papers/ offline
rgf analyze my-topic

# 4. Compare two or more topics for cross-topic bridge leads
rgf compare topic-a topic-b

# 5. Evidence-grounded overlap & anti-scooping audit (4-tier status, direct vs mention-only vs partial overlaps)
rgf novelty \
  --spec comparisons/candidates.json \
  --all-topics \
  --profile photovoltaics \
  --year-from 2020 \
  --output overlap-audit

# 6. List tracked topics or optional domain profiles
rgf list
rgf profiles
```

## Free Academic Sources (Zero API Key)
- **OpenAlex** (`openalex`) — paginated multi-disciplinary search, concepts, venues, and open-access PDF discovery.
- **arXiv** (`arxiv`) — paginated preprint search with direct PDF links.
- **Crossref** (`crossref`) — paginated DOI & publisher metadata (does not drop records lacking publisher abstracts).
- **Europe PMC** (`europepmc`) & **Semantic Scholar** (`s2`) — optional via `--sources` with graceful `HTTP 429` / `Retry-After` handling.

## Repository Layout

```text
research-gap-finder/
├── src/research_gap_finder/   # CLI, API clients, normalization, optional profiles, PDF/section parsers, analyzers, renderers
├── profiles/                  # Optional domain research profiles (e.g., photovoltaics.json)
├── topics/                    # Structured topic folders (topic.json, papers/, fetched/, reports/)
├── comparisons/               # Cross-topic and overlap/novelty audit reports
├── reports/                   # Manual verification & research roadmap deliverables
├── tests/                     # Unit & end-to-end test suite
├── CHANGELOG.md               # Version history
└── WORKFLOW.md                # Step-by-step verification playbook
```

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
