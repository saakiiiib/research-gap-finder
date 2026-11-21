# Changelog

All notable changes to `research-gap-finder` are documented in this file.

## [0.3.0] - 2026-11-21

### Fixed & Changed
- **Removed arbitrary novelty scores & hype labels:** Replaced numeric `novelty_score` (e.g., `97/100`) and labels like `WHITE_SPACE` with a transparent four-tier classification (`Already addressed`, `Partially addressed`, `Potentially open`, `Unverified`) and four separate assessment dimensions (**Novelty**, **Importance**, **Feasibility**, and **Evidence Confidence**).
- **Kept core tool discipline-agnostic:** Extracted solar-cell/photovoltaic terms and checks out of core `text_utils.py`, `coverage_matrix.py`, and `evaluation_gaps.py` into an optional research profile system (`src/research_gap_finder/profiles.py`, `profiles/photovoltaics.json`, `--profile`, `rgf profiles`).
- **Usage vs. background-mention screening:** `classify_pattern_in_paper` now distinguishes terms actively used in title/abstract/methodology/experiments/results from background mentions in introduction/related work/prior-work framing, while continuing to exclude references. Prevents false collisions and false matrix counts.
- **Already-solved temporal superseding check:** `analyze_explicit_gaps` now checks older limitations/future-work items against newer papers in the same corpus that explicitly claim to resolve them, downgrading superseded gaps to `Partially addressed` or `Already addressed`.
- **Weak-evidence & zero-hit guards:** Zero-hit coverage matrix cells and small or abstract-only samples are classified as `Unverified` rather than confirmed open gaps; full-text vs. abstract-only counts and evidence basis are tracked explicitly on every gap and citation.
- **Crossref recall fix:** Stopped dropping Crossref records lacking publisher-supplied abstracts by default (`require_abstract=False`) so DOI/title overlaps in Elsevier/Wiley/ACS/RSC journals are retained.

### Added
- **Multi-source pagination & filters:** Added pagination (`page` for OpenAlex, `offset` for Crossref, `start` for arXiv), `--doc-types` filtering, `--exclude` filtering, and `Retry-After` handling for `HTTP 429`/`5xx` responses.
- **Search provenance logging:** `rgf fetch` / `rgf scan` persist search timestamps, queries, filters, per-source successes/failures, and raw-to-deduplicated counts in `topics/<slug>/fetched/search-log.json` and embed them in generated reports.
- **Scientific text & formula normalization (`normalize.py`):** Normalizes Unicode subscripts/superscripts (`CH₃NH₃SnI₃` ↔ `CH3NH3SnI3`, `Cs₂AgBiBr₆` ↔ `Cs2AgBiBr6`), typographic dashes (`J–V` ↔ `J-V`), and diacritics for deduplication and term matching.
- **Expanded test suite (`tests/test_v03_accuracy_and_resilience.py`):** Added tests for Unicode formula deduplication, multi-page API pagination, background-mention false-match prevention, already-solved superseding checks, partial API failures / `HTTP 429` handling, search-log persistence, and optional domain profiles.

## [0.2.0] - 2026-11-21 *(local pre-PR iteration, superseded by 0.3.0)*
- Added initial `rgf novelty` CLI subcommand, parallelized multi-source API fetching (`ThreadPoolExecutor`), repeatable `--query` flags, `'Label: alias1 | alias2'` synonym syntax, OpenAlex multi-location OA PDF discovery, and self-match prevention in `rgf compare`. *(Never pushed to `origin/main`; consolidated and repaired in `0.3.0`.)*

## [0.1.0] - 2026-11-21
- Initial zero-API-key `research-gap-finder` CLI and structured workspace (`main` commit `4581c23`).
