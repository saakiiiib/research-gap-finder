"""Tests for explicit limitation, future-work, and open-problem gap mining."""

import unittest

from research_gap_finder.analyzers.explicit_gaps import analyze_explicit_gaps
from research_gap_finder.models import Paper


class TestExplicitGaps(unittest.TestCase):
    def test_suppresses_solved_motivation_claims_and_ignores_references(self) -> None:
        paper = Paper(
            paper_id="p1",
            title="FastMed Retrieval",
            authors=["A. Khan"],
            year=2025,
            has_full_text=True,
            sections={
                "introduction": (
                    "Unlike prior works that fail to handle noisy inputs, we propose FastMed. "
                    "To address this limitation, our framework overcomes latency bottlenecks."
                ),
                "limitations": (
                    "Despite its advantages, FastMed presents certain limitations. "
                    "Our method is limited to single-center English hospital datasets and cannot generalize "
                    "to low-resource pediatric populations."
                ),
                "future_work": (
                    "We leave cross-lingual adaptation and prospective clinical deployment for future work."
                ),
                "references": (
                    "Doe et al. (2020). Limitations of everything and why existing systems fail completely."
                ),
            },
        )

        gaps = analyze_explicit_gaps([paper])
        all_quotes = " ".join(ev.quote for g in gaps for ev in g.evidence)

        self.assertIn("single-center English hospital datasets", all_quotes)
        self.assertIn("cross-lingual adaptation", all_quotes)
        self.assertNotIn("Unlike prior works", all_quotes)
        self.assertNotIn("presents certain limitations", all_quotes)
        self.assertNotIn("Doe et al.", all_quotes)

    def test_clusters_recurring_limitations_across_multiple_papers(self) -> None:
        p1 = Paper(
            paper_id="p1",
            title="Study One",
            authors=["A. Rahman"],
            year=2023,
            has_full_text=True,
            sections={
                "limitations": (
                    "Our clinical prediction model is limited to single-center hospital cohorts and "
                    "cannot generalize to external pediatric populations due to severe domain shift."
                )
            },
        )
        p2 = Paper(
            paper_id="p2",
            title="Study Two",
            authors=["B. Chen"],
            year=2025,
            has_full_text=True,
            sections={
                "limitations": (
                    "A key limitation is that our clinical prediction model relies on single-center hospital "
                    "cohorts and fails to generalize to external pediatric populations under domain shift."
                )
            },
        )
        p3 = Paper(
            paper_id="p3",
            title="Study Three",
            authors=["C. Patel"],
            year=2025,
            has_full_text=False,
            sections={
                "abstract": (
                    "Despite rapid progress, causal interpretability in high-stakes medical triage "
                    "remains an open challenge with little consensus across studies."
                )
            },
        )

        gaps = analyze_explicit_gaps([p1, p2, p3])
        lim_gaps = [g for g in gaps if g.category == "explicit_limitation"]
        open_gaps = [g for g in gaps if g.category == "open_problem"]

        self.assertTrue(any(g.paper_count == 2 for g in lim_gaps))
        top_lim = max(lim_gaps, key=lambda g: g.paper_count)
        self.assertEqual(top_lim.years_spanned, [2023, 2025])
        self.assertEqual(top_lim.confidence, "high")
        self.assertTrue(len(open_gaps) >= 1)


if __name__ == "__main__":
    unittest.main()
