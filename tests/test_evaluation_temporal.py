"""Tests for evaluation/reproducibility gap auditing and temporal gap detection."""

import unittest

from research_gap_finder.analyzers.coverage_matrix import build_coverage_matrix
from research_gap_finder.analyzers.evaluation_gaps import analyze_evaluation_gaps
from research_gap_finder.analyzers.temporal_gaps import analyze_temporal_gaps
from research_gap_finder.models import Paper


class TestEvaluationAndTemporalGaps(unittest.TestCase):
    def test_flags_missing_rigor_and_benchmark_monoculture(self) -> None:
        papers = [
            Paper(
                paper_id=f"p{i}",
                title=f"Paper {i} on HotpotQA",
                year=2024,
                has_full_text=True,
                sections={
                    "experiments": (
                        "We evaluated our method on HotpotQA benchmark and report accuracy scores."
                    )
                },
            )
            for i in range(5)
        ]

        matrix, _ = build_coverage_matrix(papers)
        audit, gaps = analyze_evaluation_gaps(papers, coverage_matrix=matrix)

        self.assertEqual(audit["full_text_papers"], 5)
        self.assertTrue(any("monoculture" in g.title.lower() for g in gaps))
        self.assertTrue(any("open code / data" in g.title.lower() for g in gaps))
        self.assertTrue(any("ablation" in g.title.lower() for g in gaps))

    def test_detects_stalled_emerging_and_aging_anchor_temporal_gaps(self) -> None:
        papers = [
            Paper(
                paper_id="old1",
                title="Foundational Symbolic Logic",
                year=2019,
                citations=400,
                concepts=["Symbolic Verification"],
            ),
            Paper(
                paper_id="old2",
                title="Extended Symbolic Verification",
                year=2020,
                citations=180,
                concepts=["Symbolic Verification"],
            ),
            Paper(
                paper_id="old3",
                title="Anchor Paper",
                year=2020,
                citations=320,
                concepts=["Dense Retrieval"],
            ),
            Paper(
                paper_id="mid1",
                title="Mid Retrieval Study",
                year=2023,
                citations=20,
                concepts=["Dense Retrieval"],
            ),
            Paper(
                paper_id="new1",
                title="Speculative Tool Verification",
                year=2025,
                citations=4,
                concepts=["Speculative Verification"],
            ),
        ]

        profile, gaps = analyze_temporal_gaps(papers)
        self.assertEqual(profile["year_min"], 2019)
        self.assertEqual(profile["year_max"], 2025)
        subtypes = {g.metadata.get("subtype") for g in gaps}
        self.assertIn("stalled_theme", subtypes)
        self.assertIn("emerging_frontier", subtypes)
        self.assertIn("aging_anchors", subtypes)


if __name__ == "__main__":
    unittest.main()
