# Evidence-Grounded Research-Gap Workflow (`v0.3.0`)

This workflow keeps gap discovery reproducible, transparent, and resistant to false novelty claims.

## Step 1: Initialize a Topic (Keep Core General; Add Optional Profile If Needed)

```bash
rgf init <topic-slug> \
  --name "Readable Topic Name" \
  --query "primary query" \
  --query "alternative terminology query" \
  --year-from 2020 \
  --doc-types article,preprint
```

To enable field-specific terminology and rigor checks without altering core code, pass `--profile <name>` (list available profiles with `rgf profiles`, e.g., `--profile photovoltaics`).

## Step 2: Fetch Papers, Download Legal Open-Access Full Texts & Log Provenance

```bash
rgf fetch <topic-slug> --limit 30 --download-pdfs 8
```

- Pagination across OpenAlex, Crossref, and arXiv runs automatically when `--limit` exceeds one page.
- Every search date, query, filter, source success/failure, and deduplicated count is saved in `topics/<topic-slug>/fetched/search-log.json`.
- Add specific key papers (or local PDFs you have institutional access to) via `rgf add <topic-slug> --doi ... --arxiv ... --download-pdf` or by placing files in `topics/<topic-slug>/papers/`.

## Step 3: Analyze Gaps and Inspect Evidence Basis

```bash
rgf analyze <topic-slug>
```

Inspect `topics/<topic-slug>/reports/gap-report.md`:
- Check **Full-Text vs. Abstract-Only** counts before trusting any evaluation or matrix gap.
- Check **Potential Later Resolutions** on older limitation gaps to ensure a newer paper hasn't already solved the issue.
- Treat `0 (unobserved)` coverage-matrix cells strictly as **`Unverified`** candidate leads until checked globally with synonyms.

## Step 4: Run an Evidence-Grounded Overlap Audit (`rgf novelty`)

Prepare a candidate spec JSON (or use `--group` flags) with broad synonyms for each concept axis:

```bash
rgf novelty \
  --spec comparisons/candidates.json \
  --all-topics \
  --year-from 2019 \
  --limit 20 \
  --output overlap-audit
```

`rgf novelty` separates:
- **Direct Overlaps (`used`):** papers actively using all required axes.
- **Background-Mention-Only Hits (`mentioned_only`):** papers mentioning a term only in introduction/related-work/review framing (kept visible for auditability, not counted as direct collisions).
- **Partial Overlaps (`N-1/N`):** closest adjacent studies showing what overlaps and what differs.
- **Four Separate Dimensions:** Novelty (overlap signal), Importance, Feasibility, and Evidence Confidence.

## Step 5: Manually Verify Original Full Texts & Triage

Record final manual verification in `topics/<topic-slug>/reports/validation-notes.md` using the four-tier classification:
- **`Already addressed`** — Original papers solve the core problem directly (record DOI/URL).
- **`Partially addressed`** — Close papers solve part of the problem or use different materials/methods; narrow the research question.
- **`Potentially open`** — Multi-source, synonym-checked search plus full-text checks of closest neighbors support an unresolved question.
- **`Unverified`** — Insufficient full-text coverage, small sample, or unavailable sources; do not commit before checking further.
