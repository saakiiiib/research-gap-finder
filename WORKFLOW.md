# Collaborative Research-Gap Workflow

This repository is designed for iterative, private research-gap discovery between us — strictly focused on **identifying and validating unclosed research gaps**, not generic paper summaries.

## Step 1: Seed a Topic (Papers + Queries)
Start any new topic with:

```bash
rgf init <topic-slug> \
  --name "Readable Topic Name" \
  --query "primary search query" \
  --year-from 2021
```

Then optionally:
- Drop local PDFs, BibTeX (`.bib`), text, or Markdown excerpts into `topics/<topic-slug>/papers/`.
- Add specific seminal or recent papers directly by DOI or arXiv ID:
  ```bash
  rgf add <topic-slug> --doi 10.xxxx/xxxxx --arxiv 2401.12345 --download-pdf
  ```

## Step 2: Run a Full Gap Scan (Zero API Key)
Fetch across OpenAlex, arXiv, and Crossref, download open-access PDFs for full `Limitations` / `Future Work` parsing, and generate the report:

```bash
rgf scan <topic-slug> --limit 20 --download-pdfs 6
```

## Step 3: Refine the Coverage Matrix Taxonomy
Inspect `topics/<topic-slug>/reports/gap-report.md`. To sharpen the **Method x Context Blind-Spot Matrix** for your exact discipline, add domain-specific terms to `topics/<topic-slug>/topic.json`:

```json
{
  "custom_methods": ["Graph RAG", "Direct Preference Optimization", "Symbolic Verification"],
  "custom_contexts": ["Clinical Notes", "Low-Resource Languages", "Multi-Hop QA"]
}
```

Re-run offline without re-fetching:

```bash
rgf analyze <topic-slug>
```

## Step 4: Hunt Cross-Topic Bridge Gaps
Once we have 2 or more scanned topics, compare them to discover methods mature in Topic A that have **zero presence** in Topic B, plus shared unresolved bottlenecks:

```bash
rgf compare <topic-a> <topic-b>
```

Outputs are saved under `comparisons/<topic-a>__vs__<topic-b>.md` and `.json`.

## Step 5: Triage & Verify Candidate Gaps Together
Use `topics/<topic-slug>/reports/validation-notes.md` to mark each shortlisted `GAP-*` item as:
- `[CONFIRMED]` — verified still open against the newest preprints/publications.
- `[PARTIALLY CLOSED]` — narrowed down to the remaining sub-gap.
- `[ALREADY SOLVED]` — eliminated with citation proof.
