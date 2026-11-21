"""Tests for academic text cleaning and section boundary detection."""

import unittest

from research_gap_finder.parsers.sections import clean_extracted_text, split_academic_sections


class TestSectionParsing(unittest.TestCase):
    def test_dehyphenates_and_normalizes_ligatures(self) -> None:
        raw = "We evaluate generaliza-\ntion on ef\ufb01cient models.\n\n12\n\nNext paragraph."
        cleaned = clean_extracted_text(raw)
        self.assertIn("generalization", cleaned)
        self.assertIn("efficient", cleaned)
        self.assertNotIn("\n12\n", cleaned)

    def test_splits_limitations_future_work_and_isolates_references(self) -> None:
        paper_text = """
Title of Paper

Abstract:
This work studies multimodal retrieval in clinical settings.

1. Introduction
Prior methods suffer from high latency. To address this limitation, we propose FastMed.

2. Methodology
We train a transformer model on synthetic clinical records.

6. Limitations
Our evaluation is limited to English hospital notes and does not account for pediatric cohorts.

7. Future Work
We leave longitudinal multi-center validation for future work.

References
[1] Smith et al. (2022). Limitations of Clinical Transformers and Open Problems in Medicine.
"""
        sections = split_academic_sections(paper_text)
        self.assertIn("abstract", sections)
        self.assertIn("introduction", sections)
        self.assertIn("limitations", sections)
        self.assertIn("future_work", sections)
        self.assertIn("references", sections)

        self.assertIn("pediatric cohorts", sections["limitations"])
        self.assertIn("longitudinal multi-center", sections["future_work"])
        self.assertIn("Smith et al.", sections["references"])
        self.assertNotIn("Smith et al.", sections["future_work"])

    def test_strips_preprint_margin_line_numbers(self) -> None:
        numbered_lines = [f"{880 + i} Body line {i} of the preprint draft." for i in range(18)]
        numbered_lines.append("901 3.2 Limitations")
        numbered_lines.append("902 Our graph model struggles with noisy multi-hop clinical entities.")
        sections = split_academic_sections("\n".join(numbered_lines))
        self.assertIn("limitations", sections)
        self.assertIn("noisy multi-hop clinical entities", sections["limitations"])
        self.assertNotIn("902", sections["limitations"])


if __name__ == "__main__":
    unittest.main()
