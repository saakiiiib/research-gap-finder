"""Collaborative Markdown templates for manual/agent gap validation."""

from __future__ import annotations


def render_validation_notes_template(topic_slug: str, topic_name: str) -> str:
    return f"""# Gap Validation Log: {topic_name} (`{topic_slug}`)

Use this file to triage candidate gaps surfaced in `gap-report.md` together before committing to a research paper or experiment.

## Triage Status Legend
- `[CONFIRMED]` — Checked recent literature; gap is genuinely open and worth pursuing.
- `[PARTIALLY CLOSED]` — Recent paper addressed part of it; narrow the scope.
- `[ALREADY SOLVED]` — Found paper that already closes this gap (link below).
- `[LOW VALUE]` — Technically open, but not high-impact or not feasible.

---

## Shortlisted Candidate Gaps

| Gap ID | Status | Novelty Check (Latest Papers Checked) | Feasibility Notes | Next Action |
| --- | --- | --- | --- | --- |
| `GAP-LIM-001` | `[PENDING]` | | | |
| `GAP-MAT-001` | `[PENDING]` | | | |
| `GAP-CON-001` | `[PENDING]` | | | |

---

## Custom Taxonomy Refinements
If `gap-report.md` missed key domain-specific methods or datasets, add them to `../topic.json` under `custom_methods` and `custom_contexts`, then re-run:

```bash
rgf analyze {topic_slug}
```
"""
