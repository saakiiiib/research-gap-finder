"""Tests for cross-paper contradiction and explicit conflict detection."""

import unittest

from research_gap_finder.analyzers.contradictions import analyze_contradictions
from research_gap_finder.models import Paper


class TestContradictions(unittest.TestCase):
    def test_detects_polarity_clash_and_explicit_conflict(self) -> None:
        p1 = Paper(
            paper_id="p1",
            title="Chain of Thought Helps Clinical Triage",
            authors=["M. Ali"],
            year=2024,
            sections={
                "results": (
                    "Chain-of-thought prompting significantly improves diagnostic triage accuracy "
                    "for emergency radiology reports across hospital benchmarks."
                )
            },
        )
        p2 = Paper(
            paper_id="p2",
            title="Prompting Fails on Clinical Triage",
            authors=["S. Lin"],
            year=2025,
            sections={
                "results": (
                    "Chain-of-thought prompting does not improve diagnostic triage accuracy "
                    "for emergency radiology reports and yields no statistically significant improvement."
                ),
                "discussion": (
                    "Contrary to previous studies, we observed conflicting results when clinical notes contain noisy abbreviations."
                ),
            },
        )

        gaps = analyze_contradictions([p1, p2])
        self.assertTrue(len(gaps) >= 2)
        self.assertTrue(any(g.paper_count == 2 and g.facet == "Cross-Paper Contradiction" for g in gaps))
        self.assertTrue(any(g.metadata.get("type") == "explicit_conflict" for g in gaps))


if __name__ == "__main__":
    unittest.main()
