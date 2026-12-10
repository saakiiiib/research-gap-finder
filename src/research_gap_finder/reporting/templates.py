"""Collaborative Markdown templates for manual/agent gap validation."""

from __future__ import annotations


def render_validation_notes_template(topic_slug: str, topic_name: str) -> str:
    return f"""# Gap Validation Log: {topic_name} (`{topic_slug}`)

Use this file to manually verify candidate gaps surfaced in `gap-report.md` against full-text papers before committing to a study.

## Four-Tier Gap Classification Legend
- **`Already addressed`** — Original published papers directly solve the proposed problem (cite DOI/URL).
- **`Partially addressed`** — Related papers solve part of it or use a different material/method; specify the remaining sub-gap.
- **`Potentially open`** — Multi-source, synonym-checked search plus full-text checks of closest neighbors support an unresolved question (still not proof of 100% global absence).
- **`Unverified`** — Insufficient full-text coverage, small search sample, or unavailable sources; requires further checking.

---

## Shortlisted Candidate Gaps

| Gap ID | Status | Closest Existing Papers (DOI / Full-Text Checked?) | Importance & Feasibility Notes | Next Verification Step |
| --- | --- | --- | --- | --- |
| `GAP-LIM-001` | `Unverified` | | | |
| `GAP-MAT-001` | `Unverified` | | | |
| `GAP-CON-001` | `Unverified` | | | |

---

## Optional Profile & Custom Taxonomy Refinements
Keep core detection general. To activate a domain profile (e.g., `photovoltaics`) or refine synonym terms, edit `../topic.json` (`profile`, `custom_methods`, `custom_contexts`) and re-run offline:

```bash
rgf analyze {topic_slug}
```
"""
