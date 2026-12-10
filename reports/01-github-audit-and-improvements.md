# Report 1 — GitHub Audit and Improvements

**Repository:** `https://github.com/saakiiiib/research-gap-finder`  
**Local workspace:** `/home/antigravity/saakiiiib/research-gap-finder`  
**Audit & Upgrade Date:** 2026-11-21 (UTC)  
**Development Branch:** `feat/v0.3-evidence-grounded-gap-finder` (`main` untouched at `4581c23`)

---

## 1. Executive Summary

Before auditing the five solar-cell research topics, we inspected the full `research-gap-finder` repository, compared local files against GitHub `main`, verified why the earlier PDF claimed version `0.2.0` while GitHub still showed `0.1.0`, fixed the core reliability and scientific-accuracy weaknesses, and upgraded the tool to **`v0.3.0`** on an isolated development branch.

All **25 automated unit tests** pass (`0.099 s`), live API checks confirm that **OpenAlex**, **arXiv**, and **Crossref** work without API keys, and a controlled end-to-end verification confirmed that the upgraded tool correctly flags saturated work as **`Already addressed`** while avoiding arbitrary novelty scores and false claims of "100% novelty."

---

## 2. Root Cause of the `0.1.0` vs. `0.2.0` Discrepancy

| Location | Git Commit | Reported Version | State Observed |
| :--- | :--- | :--- | :--- |
| Remote `origin/main` | `4581c23` | `0.1.0` | Initial commit only (`Initial commit: zero-API-key research-gap-finder CLI and structured workspace`). |
| Local working tree (prior to this audit) | Uncommitted edits on top of `4581c23` | `0.2.0` | Earlier `v0.2.0` additions (`novelty.py`, Crossref source, solar-cell aliases) existed only as uncommitted local edits and untracked files in `topics/` and `comparisons/`; they were never committed or pushed to GitHub. |
| Development branch `feat/v0.3-evidence-grounded-gap-finder` | `76efdd9` (+ report commit) | `0.3.0` | Preserves all working functionality, isolates changes cleanly off `main`, fixes methodological flaws found in `0.1.0`/`0.2.0`, and is prepared as a Pull Request. |

**Confirmed Fact:** `main` remains completely unmodified at `4581c23` (`origin/main`). All existing local research folders (`topics/*` and earlier files in `comparisons/`) were preserved untouched on disk.

---

## 3. Specific Bugs & Methodological Weaknesses Found

Inspecting the `0.1.0` codebase and uncommitted `0.2.0` changes revealed eight concrete weaknesses that could produce misleading research-gap conclusions:

1. **Arbitrary novelty scores & overconfident labels (`novelty.py`):** The earlier `0.2.0` audit assigned numeric scores (such as `97/100`) and labeled zero-hit queries as `WHITE_SPACE`, encouraging claims like "0 competing papers" even when most records were abstract-only.
2. **Dropped publisher overlaps in Crossref (`sources/crossref.py`):** `require_abstract=True` was enabled by default. Because many Elsevier, Wiley, ACS, and Springer Crossref records omit abstracts, valid overlapping papers were silently filtered out before gap checking.
3. **No pagination (`sources/openalex.py`, `crossref.py`, `arxiv.py`):** Queries stopped at a single API page, truncating broad topic searches and missing relevant studies.
4. **Weak Unicode & chemical-formula deduplication (`sources/base.py`, `analyzers/text_utils.py`):** Identical titles written as `CH₃NH₃SnI₃` vs. `CH3NH3SnI3`, `Cs₂AgBiBr₆` vs. `Cs2AgBiBr6`, or `J–V` vs. `J-V` could fail deduplication or miss regex matching.
5. **No distinction between active usage and background mention (`analyzers/text_utils.py`, `novelty.py`):** A review or paper mentioning a method in its Introduction or Related Work section (or inside references) could be miscounted as an active experimental or methodological match.
6. **No "already-solved" temporal check (`analyzers/explicit_gaps.py`):** Older papers stating a limitation (e.g., from 2019–2021) were reported as open gaps even when newer papers in the same corpus directly addressed that limitation.
7. **No weak-evidence guard (`analyzers/coverage_matrix.py`, `novelty.py`):** Sparse cells (`0` papers) or small abstract-only pools were presented as confirmed gaps instead of being marked **`Unverified`**.
8. **Hard-coded solar-cell terms inside general core code (`analyzers/text_utils.py`, `evaluation_gaps.py`):** Photovoltaics terminology was mixed directly into the general-purpose gap detector instead of living in an optional domain profile.

---

## 4. Summary of `v0.3.0` Improvements Implemented

All changes were implemented using Python's standard library (zero paid APIs, zero mandatory API keys) while keeping `research-gap-finder` a **general academic research tool**:

### A. Literature Search, Deduplication, and Provenance
- **Pagination across all three free sources:** Added `page` pagination in `src/research_gap_finder/sources/openalex.py`, `offset` pagination in `src/research_gap_finder/sources/crossref.py`, and `start` pagination in `src/research_gap_finder/sources/arxiv.py`.
- **Crossref recall fix:** Set `require_abstract=False` by default so title/DOI overlaps from major closed-access publishers are never dropped silently.
- **Filtering & resilience:** Added publication year (`--from-year`, `--to-year`), document-type (`--doc-types`), and term exclusion (`--exclude`) filters, plus `Retry-After` backoff for HTTP `429` / `5xx` errors and partial-failure logging (if one source fails, remaining sources continue and the failure is recorded).
- **Scientific-formula-aware deduplication:** Added `src/research_gap_finder/normalize.py` to fold Unicode subscripts/superscripts (`CH₃NH₃SnI₃` ↔ `CH3NH3SnI3`), typographic dashes (`J–V` ↔ `J-V`), and diacritics during DOI / arXiv ID / normalized-title deduplication.
- **Search provenance logs:** Every search now writes a structured `SearchRunRecord` (UTC timestamp, queries, filters, active sources, failed sources, counts) to `search-log.json` and embeds scope metadata in Markdown/JSON reports.
- **Full-text vs. abstract separation:** Every paper and finding explicitly tracks `evidence_basis` (`full_text`, `mixed`, or `abstract_only`).

### B. Gap Detection, Optional Domain Profiles, and Anti-Scooping Audit
- **Optional Research Profile System:** Added `src/research_gap_finder/profiles.py`, `rgf profiles` CLI command, `--profile` flag, and `profiles/photovoltaics.json`. General core modules (`text_utils.py`, `coverage_matrix.py`, `evaluation_gaps.py`) no longer hard-code solar-cell terms.
- **Usage vs. background-mention screening:** Added `classify_pattern_in_paper()` in `src/research_gap_finder/analyzers/text_utils.py` to strip reference sections and separate active usage from intro/background mentions (`direct_overlaps` vs. `mention_only_matches` vs. `partial_overlaps`).
- **Already-solved temporal check:** Added `_find_later_resolutions()` in `src/research_gap_finder/analyzers/explicit_gaps.py` so older stated limitations addressed by newer papers in the corpus are downgraded to `Partially addressed` or `Already addressed` with linking citations.
- **4-tier gap classification & separated dimensions:** Replaced numeric novelty scores and `WHITE_SPACE` with four explicit classes — **`Already addressed`**, **`Partially addressed`**, **`Potentially open`**, and **`Unverified`** — and separated **Novelty (overlap signal)**, **Importance**, **Feasibility**, and **Evidence Confidence**, alongside separate **Confirmed Facts** vs. **Interpretations & Evidence Limitations** blocks.

### C. Documentation & Versioning
- Updated `pyproject.toml` and `src/research_gap_finder/__init__.py` to `0.3.0`.
- Updated `README.md`, `WORKFLOW.md`, and added `CHANGELOG.md`.

---

## 5. Verification & Executed Test Results

Every test listed below was executed directly in the workspace (nothing was assumed or skipped):

### 1. Automated Unit Test Suite
- **Command:** `PYTHONPATH=src python3 -m unittest discover -s tests -v`
- **Result:** **25 / 25 tests PASSED** (0 failures, 0 errors, `0.099 s`).
- **Coverage verified:**
  - `tests/test_pipeline.py` — existing end-to-end workspace, ingest, analysis, and reporting workflow.
  - `tests/test_novelty_and_aliases.py` — alias expansion, 4-tier overlap audit statuses (`Already addressed` / `Partially addressed` / `Potentially open` / `Unverified`), and verification that arbitrary numeric novelty scores are removed.
  - `tests/test_v03_accuracy_and_resilience.py` — Unicode chemical-formula deduplication, multi-page API pagination, `search-log.json` provenance persistence, active-usage vs. background-mention false-match rejection, already-solved temporal superseding checks, HTTP `429` / partial source failure resilience, weak-evidence `Unverified` guards, and optional domain profiles (`photovoltaics` vs. general mode).

### 2. Live API Health Check
- **Command:** `PYTHONPATH=src python3 -m research_gap_finder.cli doctor --check-apis`
- **Result:** OpenAlex (`OK`), arXiv (`OK`), Crossref (`OK`) — all functioning without API keys.

### 3. Controlled Live Literature Overlap Audit
- **Spec:** `comparisons/v03-five-topics-spec.json`
- **Output:** `comparisons/v03-five-topics-overlap-audit.md` and `.json` (executed `2026-11-21T23:39:56Z`).
- **Positive-control check:** A deliberately saturated topic (`CONTROL-SATURATED`: standard forward `SCAPS-1D` + `XGBoost/RF` + `SHAP` on single-junction lead-free PSCs) was tested alongside the five candidate topics.
  - **Result:** Correctly classified **`Already addressed`** (`high` evidence confidence, **37 direct overlaps**, **189 partial overlaps** across **931** deduplicated records).
- **Mention-only filtering check:** Review paper `10.1038/s44296-025-00073-9` (*npj Materials Sustainability*, 2025) was properly separated into **Background-Mention-Only Hits** instead of triggering a false direct-usage collision.

---

## 6. Remaining Limitations of `research-gap-finder` v0.3.0

Users should keep four honest limitations in mind when interpreting tool outputs:

1. **Abstract-only coverage dominates free indices:** Even with Unpaywall/arXiv/OA PDF fetching, most records returned by OpenAlex and Crossref are abstract-only (`~96%` in our live audit). A sub-experiment described only in a paywalled methods section or supplementary table will not be detected automatically.
2. **Keyword/regex boundaries are imperfect:** Very broad synonyms can occasionally create false direct hits (for example, in our live audit, two forward `SCAPS-1D` papers matched `TOPIC-1` because they included a brief capacitance plot alongside ML optimization, and one forward paper matched `TOPIC-4` due to a broad indoor/lighting mention), while newly coined terminology can hide competitors (for example, *Diekmann et al.*, 2026 used "drift-diffusion" + "EIS" rather than "SCAPS-1D"). **Manual full-text reading of top neighbors and independent web searches remain mandatory.**
3. **API rate limits during large sweeps:** Crossref can throttle burst queries (`HTTP 429`). Although `v0.3.0` now retries with `Retry-After` backoff and logs failed sources cleanly, very large multi-topic runs should use moderate page counts.
4. **Importance and Feasibility cannot be judged by software:** The tool now marks `Importance` and `Feasibility` explicitly as requiring domain-researcher evaluation rather than inventing automated scores.

---

## 7. Git Branch and Pull Request Details

- **Base branch:** `main` (untouched at `4581c23`)
- **Development branch:** `feat/v0.3-evidence-grounded-gap-finder`
- **Core code commit:** `76efdd9` (`feat(v0.3.0): evidence-grounded gap detection, pagination, profiles, and 4-tier overlap audit`, 31 files changed)
- **Reports & verification artifacts commit:** Added in `reports/` and `comparisons/v03-five-topics-*` on the same development branch.
- **Pull Request:** [#2 — `feat(v0.3.0): Evidence-grounded gap detection, optional profiles, and 5-topic lead-free PSC verification reports`](https://github.com/saakiiiib/research-gap-finder/pull/2) (opened against `main` for your review and approval before any merge).
