"""Tests for academic source parsers, deduplication, and local file parsers."""

import tempfile
import unittest
from pathlib import Path

from research_gap_finder.models import Paper
from research_gap_finder.parsers.text_parser import parse_local_file
from research_gap_finder.sources.arxiv import _parse_atom_entries
from research_gap_finder.sources.base import deduplicate_papers
from research_gap_finder.sources.crossref import _clean_jats_abstract
from research_gap_finder.sources.openalex import reconstruct_abstract


class TestSourcesAndParsers(unittest.TestCase):
    def test_openalex_reconstruct_abstract(self) -> None:
        inv = {"Research": [0], "gaps": [1], "matter.": [2]}
        self.assertEqual(reconstruct_abstract(inv), "Research gaps matter.")

    def test_crossref_clean_jats_abstract(self) -> None:
        raw = "<jats:title>Abstract</jats:title><jats:p>This study &amp; analysis tests <b>gaps</b>.</jats:p>"
        self.assertEqual(_clean_jats_abstract(raw), "This study & analysis tests gaps.")

    def test_arxiv_atom_parser(self) -> None:
        sample_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/2501.01234v1</id>
            <published>2025-01-05T00:00:00Z</published>
            <title>Open Challenges in Graph Retrieval</title>
            <summary>Graph retrieval remains largely unexplored for multilingual noisy inputs.</summary>
            <author><name>Jane Doe</name></author>
            <category term="cs.CL"/>
            <link title="pdf" href="https://arxiv.org/pdf/2501.01234v1.pdf"/>
          </entry>
        </feed>
        """
        papers = _parse_atom_entries(sample_xml)
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0].arxiv_id, "2501.01234")
        self.assertEqual(papers[0].year, 2025)
        self.assertIn("cs.CL", papers[0].concepts)

    def test_deduplication_prefers_full_text_and_merges_metadata(self) -> None:
        api_paper = Paper(
            paper_id="openalex-W1",
            title="Clinical Reasoning Gaps",
            authors=["N. Ahmed"],
            year=2025,
            doi="10.1000/test.1",
            citations=42,
            concepts=["Clinical Reasoning"],
            abstract="Short abstract.",
            has_full_text=False,
        )
        local_paper = Paper(
            paper_id="local-pdf-1",
            title="Clinical Reasoning Gaps",
            doi="https://doi.org/10.1000/test.1",
            full_text="Full body text with Limitations section.",
            sections={"limitations": "Sample size is small."},
            has_full_text=True,
        )
        merged = deduplicate_papers([api_paper, local_paper])
        self.assertEqual(len(merged), 1)
        self.assertTrue(merged[0].has_full_text)
        self.assertEqual(merged[0].citations, 42)
        self.assertEqual(merged[0].authors, ["N. Ahmed"])

    def test_local_bibtex_and_markdown_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bib_path = Path(tmp) / "refs.bib"
            bib_path.write_text(
                "@article{khan2024,\n"
                "  title = {Gaps in Rural Telemedicine},\n"
                "  author = {A. Khan and B. Roy},\n"
                "  year = {2024},\n"
                "  journal = {Health Informatics},\n"
                "  abstract = {Longitudinal outcomes remain largely unexplored in rural clinics.}\n"
                "}\n",
                encoding="utf-8",
            )
            md_path = Path(tmp) / "note_2025.md"
            md_path.write_text(
                "# Edge Inference Constraints\n\n"
                "## Limitations\n"
                "Our quantized transformer is limited to short contexts and degrades under noisy sensors.\n",
                encoding="utf-8",
            )
            bib_papers = parse_local_file(bib_path)
            md_papers = parse_local_file(md_path)

            self.assertEqual(len(bib_papers), 1)
            self.assertEqual(bib_papers[0].year, 2024)
            self.assertEqual(len(md_papers), 1)
            self.assertIn("limitations", md_papers[0].sections)


if __name__ == "__main__":
    unittest.main()
