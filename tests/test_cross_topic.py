"""Tests for cross-topic bridge gap comparisons."""

import unittest

from research_gap_finder.analyzers.cross_topic import compare_topic_reports
from research_gap_finder.analyzers.pipeline import run_gap_pipeline
from research_gap_finder.models import Paper


class TestCrossTopicComparison(unittest.TestCase):
    def test_surfaces_method_transfer_and_shared_bottlenecks(self) -> None:
        topic_a_papers = [
            Paper(
                paper_id="a1",
                title="RAG with Causal Inference in Finance",
                year=2024,
                has_full_text=True,
                sections={
                    "methodology": "We apply retrieval-augmented generation with causal inference.",
                    "limitations": "Our system is limited to English documents and fails to generalize under domain shift.",
                },
            ),
            Paper(
                paper_id="a2",
                title="Evaluating Causal Inference for Financial RAG",
                year=2025,
                has_full_text=True,
                sections={
                    "methodology": "Causal inference combined with retrieval-augmented generation reduces confounding.",
                    "limitations": "Evaluation remains limited to English datasets with severe domain shift issues.",
                },
            ),
        ]

        topic_b_papers = [
            Paper(
                paper_id="b1",
                title="Federated Learning for Hospital Triage",
                year=2024,
                has_full_text=True,
                sections={
                    "methodology": "We train federated learning models across hospital nodes with differential privacy.",
                    "limitations": "Our clinical model is limited to English records and fails to generalize under domain shift.",
                },
            ),
            Paper(
                paper_id="b2",
                title="Privacy-Preserving Federated Clinical Models",
                year=2025,
                has_full_text=True,
                sections={
                    "methodology": "Federated learning preserves patient privacy across clinics.",
                    "limitations": "Models remain limited to English hospital notes and suffer from domain shift.",
                },
            ),
        ]

        rep_a = run_gap_pipeline(topic_a_papers, "finance-rag", "Finance RAG")
        rep_b = run_gap_pipeline(topic_b_papers, "clinical-fl", "Clinical Federated Learning")
        cross = compare_topic_reports([rep_a, rep_b])

        subtypes = {g.metadata.get("subtype") for g in cross.gaps}
        self.assertIn("method_transfer", subtypes)
        self.assertIn("shared_limitation", subtypes)
        self.assertTrue(all(g.gap_id.startswith("GAP-XTP-") for g in cross.gaps))


if __name__ == "__main__":
    unittest.main()
