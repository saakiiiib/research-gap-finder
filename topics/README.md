# Topics Workspace

Each research topic gets its own self-contained folder created via `rgf init <slug>` or `rgf scan <slug> --query "..."`:

```text
topics/<slug>/
├── topic.json                  # Queries, year bounds, custom_methods, custom_contexts
├── papers/                     # Drop local PDFs, .txt, .md, .bib, or .json papers here
├── fetched/
│   ├── papers.json             # Deduplicated papers fetched from OpenAlex / arXiv / Crossref
│   ├── local_ingested.json     # Parsed local papers from papers/
│   └── pdfs/                   # Optional downloaded open-access PDFs (gitignored)
└── reports/
    ├── gap-report.md           # Strictly research-gap-only report
    ├── gap-report.json         # Machine-readable gap data (also used by `rgf compare`)
    └── validation-notes.md     # Collaborative human + agent triage checklist
```

Use `_template/` as a reference schema for `topic.json`.
