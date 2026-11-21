"""Tests for Method x Context coverage matrix and blind-spot gap detection."""

import unittest

from research_gap_finder.analyzers.coverage_matrix import build_coverage_matrix
from research_gap_finder.models import Paper, TopicConfig


class TestCoverageMatrix(unittest.TestCase):
    def test_detects_zero_coverage_blind_spot_and_custom_taxonomy(self) -> None:
        # 2 papers use RAG on Synthetic datasets, 2 papers use Fine-Tuning on Multilingual datasets
        # -> (RAG x Multilingual) and (Fine-Tuning x Synthetic) should be flagged as 0-count blind spots!
        papers = [
            Paper(
                paper_id="p1",
                title="RAG on Synthetic Data",
                year=2024,
                abstract="We apply retrieval-augmented generation evaluated on synthetic benchmark tasks using GraphRAG.",
            ),
            Paper(
                paper_id="p2",
                title="Improving RAG with Synthetic Queries",
                year=2025,
                abstract="Retrieval-augmented generation improves recall on synthetic data with GraphRAG pipelines.",
            ),
            Paper(
                paper_id="p3",
                title="Fine-tuning for Multilingual QA",
                year=2024,
                abstract="Parameter-efficient fine-tuning via LoRA on multilingual non-English corpora in Arabic and Bengali.",
            ),
            Paper(
                paper_id="p4",
                title="LoRA Multilingual Benchmarks",
                year=2025,
                abstract="We benchmark LoRA fine-tuning across multilingual low-resource languages.",
            ),
        ]
        config = TopicConfig(
            slug="llm-qa",
            name="LLM QA",
            custom_methods=["GraphRAG"],
            custom_contexts=["Bengali"],
        )

        matrix, gaps = build_coverage_matrix(papers, config=config)
        self.assertIn("GraphRAG", matrix.methods)
        self.assertIn("Retrieval-Augmented Generation (RAG)", matrix.methods)
        self.assertIn("Multilingual / Non-English", matrix.contexts)
        self.assertEqual(
            matrix.counts["Retrieval-Augmented Generation (RAG)"]["Multilingual / Non-English"],
            0,
        )

        blind_spots = [g for g in gaps if g.category == "coverage_blind_spot"]
        self.assertTrue(
            any(
                g.metadata.get("method") == "Retrieval-Augmented Generation (RAG)"
                and g.metadata.get("context") == "Multilingual / Non-English"
                for g in blind_spots
            )
        )


if __name__ == "__main__":
    unittest.main()
