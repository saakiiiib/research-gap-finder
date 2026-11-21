"""End-to-end CLI workflow tests in an isolated temporary workspace."""

import json
import tempfile
import unittest
from pathlib import Path

from research_gap_finder.cli import main


class TestCliEndToEnd(unittest.TestCase):
    def test_init_ingest_analyze_compare_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)

            # Initialize two topics
            self.assertEqual(
                main(["--workspace", str(ws), "init", "topic-alpha", "--name", "Topic Alpha", "--query", "alpha"]),
                0,
            )
            self.assertEqual(
                main(["--workspace", str(ws), "init", "topic-beta", "--name", "Topic Beta", "--query", "beta"]),
                0,
            )

            # Drop local full-text papers into each topic's papers/ directory
            (ws / "topics" / "topic-alpha" / "papers" / "a1.md").write_text(
                "# Causal RAG in Legal Review\n"
                "Year: 2024\n\n"
                "## Methodology\n"
                "We use retrieval-augmented generation with causal inference on synthetic legal benchmarks.\n\n"
                "## Limitations\n"
                "Our method is limited to English contracts and fails to generalize to low-resource jurisdictions.\n\n"
                "## Future Work\n"
                "We leave multilingual real-world deployment for future work.\n",
                encoding="utf-8",
            )
            (ws / "topics" / "topic-alpha" / "papers" / "a2.md").write_text(
                "# Stress-Testing Legal RAG\n"
                "Year: 2025\n\n"
                "## Methodology\n"
                "We evaluate retrieval-augmented generation with causal inference on synthetic legal datasets.\n\n"
                "## Limitations\n"
                "Our system remains limited to English statutes and cannot generalize across low-resource jurisdictions.\n",
                encoding="utf-8",
            )
            (ws / "topics" / "topic-beta" / "papers" / "b1.md").write_text(
                "# Federated Medical Triage\n"
                "Year: 2024\n\n"
                "## Methodology\n"
                "We apply federated learning across hospital nodes with real-world patient cohorts.\n\n"
                "## Limitations\n"
                "Our clinical model is limited to English notes and fails to generalize to low-resource clinics.\n",
                encoding="utf-8",
            )
            (ws / "topics" / "topic-beta" / "papers" / "b2.md").write_text(
                "# Privacy in Clinical Federated Models\n"
                "Year: 2025\n\n"
                "## Methodology\n"
                "Federated learning is benchmarked on clinical cohorts.\n\n"
                "## Limitations\n"
                "Performance is restricted to English hospitals and fails to generalize to low-resource clinics.\n",
                encoding="utf-8",
            )

            # Analyze both offline
            self.assertEqual(main(["--workspace", str(ws), "analyze", "topic-alpha"]), 0)
            self.assertEqual(main(["--workspace", str(ws), "analyze", "topic-beta"]), 0)

            alpha_md = ws / "topics" / "topic-alpha" / "reports" / "gap-report.md"
            alpha_json = ws / "topics" / "topic-alpha" / "reports" / "gap-report.json"
            self.assertTrue(alpha_md.is_file())
            self.assertTrue(alpha_json.is_file())

            report_data = json.loads(alpha_json.read_text(encoding="utf-8"))
            self.assertEqual(report_data["stats"]["total_papers"], 2)
            self.assertGreater(len(report_data["gaps"]), 0)

            # Compare both topics
            self.assertEqual(main(["--workspace", str(ws), "compare", "topic-alpha", "topic-beta"]), 0)
            cmp_md = ws / "comparisons" / "topic-alpha__vs__topic-beta.md"
            cmp_json = ws / "comparisons" / "topic-alpha__vs__topic-beta.json"
            self.assertTrue(cmp_md.is_file())
            self.assertTrue(cmp_json.is_file())

            # List and doctor
            self.assertEqual(main(["--workspace", str(ws), "list"]), 0)
            self.assertEqual(main(["--workspace", str(ws), "doctor"]), 0)


if __name__ == "__main__":
    unittest.main()
