"""Tests for synonym-group taxonomies, 0-hit unverified leads, and evidence-grounded `rgf novelty`."""

import json
import tempfile
import unittest
from pathlib import Path

from research_gap_finder.analyzers.coverage_matrix import build_coverage_matrix
from research_gap_finder.analyzers.novelty import audit_candidates_novelty
from research_gap_finder.cli import main
from research_gap_finder.models import Paper, TopicConfig


class TestNoveltyAndAliases(unittest.TestCase):
    def test_synonym_aliases_and_zero_adoption_unverified_leads(self) -> None:
        papers = [
            Paper(
                paper_id=f"p{i}",
                title=f"SCAPS-1D Simulation of FASnI3 Perovskite Cell {i}",
                year=2025,
                abstract="We combine SCAPS-1D simulation with XGBoost and SHAP on FASnI3 planar cells.",
            )
            for i in range(6)
        ]
        config = TopicConfig(
            slug="lf-psc",
            name="Lead-Free PSC",
            custom_methods=[
                "Boosted Trees: xgboost | catboost | random forest",
                "Invertible Inverse Design: invertible neural network | normalizing flow | cinn",
            ],
            custom_contexts=[
                "Tin Perovskite: fasni3 | masni3 | cssni3",
                "Impedance Spectroscopy: nyquist | impedance spectroscopy | admittance",
            ],
        )

        matrix, gaps = build_coverage_matrix(papers, config=config)
        self.assertEqual(matrix.method_support["Boosted Trees"], 6)
        self.assertEqual(matrix.method_support["Invertible Inverse Design"], 0)
        self.assertEqual(matrix.context_support["Tin Perovskite"], 6)
        self.assertEqual(matrix.context_support["Impedance Spectroscopy"], 0)

        zero_gaps = [g for g in gaps if g.metadata.get("subtype") in ("zero_adoption_method", "zero_adoption_context")]
        self.assertEqual(len(zero_gaps), 2)
        # Missing keywords in a local sample must be classified as Unverified, not confirmed novel
        for g in zero_gaps:
            self.assertEqual(g.status, "Unverified")

    def test_offline_overlap_positive_and_negative_examples(self) -> None:
        # Build a realistic 25-paper pool: 4 papers directly address SAT-01, 2 near-neighbors for NEW-01
        papers = [
            Paper(
                paper_id=f"sat-{i}",
                title=f"XGBoost and SCAPS-1D Optimization of MASnI3 Solar Cell {i}",
                year=2025,
                venue="Solar Energy",
                doi=f"10.1000/sat.{i}",
                has_full_text=True,
                sections={
                    "abstract": "We optimize MASnI3 lead-free perovskite solar cells using SCAPS-1D and XGBoost.",
                    "methodology": "We run SCAPS-1D simulations on MASnI3 and train XGBoost regressors.",
                },
            )
            for i in range(4)
        ] + [
            Paper(
                paper_id=f"near-{i}",
                title=f"Impedance Spectroscopy of FASnI3 Perovskite Solar Cells in SCAPS-1D ({i})",
                year=2025,
                venue="Solar Energy Materials and Solar Cells",
                doi=f"10.1000/near.{i}",
                has_full_text=True,
                sections={
                    "abstract": "We simulate Nyquist impedance spectroscopy of FASnI3 cells in SCAPS-1D.",
                    "methodology": "SCAPS-1D impedance spectroscopy was simulated for FASnI3 devices.",
                },
            )
            for i in range(2)
        ] + [
            Paper(
                paper_id=f"bg-{i}",
                title=f"General Lead-Free Perovskite Transport Study {i}",
                year=2024,
                abstract="We simulate CsSnBr3 thin-film solar cells in SCAPS-1D without machine learning.",
            )
            for i in range(20)
        ]

        specs = [
            {
                "id": "SAT-01",
                "title": "Standard Boosted Tree Regression on Tin PSC in SCAPS-1D",
                "groups": [
                    "Sim: scaps-1d | scaps",
                    "Tin: masni3 | fasni3",
                    "TreeML: xgboost | random forest",
                ],
            },
            {
                "id": "NEW-01",
                "title": "Invertible Neural Network Impedance Defect Inversion in Tin PSC",
                "groups": [
                    "Sim: scaps-1d | scaps",
                    "Tin: masni3 | fasni3",
                    "Impedance: impedance spectroscopy | nyquist",
                    "InvertibleML: invertible neural | normalizing flow",
                ],
            },
        ]

        report = audit_candidates_novelty(specs, base_papers=papers, live_fetch=False)
        by_id = {c.candidate_id: c for c in report.candidates}

        self.assertEqual(by_id["SAT-01"].exact_collision_count, 4)
        self.assertEqual(by_id["SAT-01"].status, "Already addressed")
        self.assertEqual(by_id["SAT-01"].evidence_confidence, "high")

        self.assertEqual(by_id["NEW-01"].exact_collision_count, 0)
        self.assertEqual(by_id["NEW-01"].near_neighbor_count, 2)
        self.assertEqual(by_id["NEW-01"].status, "Potentially open")
        self.assertEqual(by_id["NEW-01"].partial_overlaps[0].missing_groups, ["InvertibleML"])
        # Ensure arbitrary numeric novelty_score no longer exists
        self.assertNotIn("novelty_score", by_id["NEW-01"].to_dict())

    def test_cli_novelty_offline_spec_marks_small_pool_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            main(["--workspace", str(ws), "init", "psc-test", "--name", "PSC Test"])
            (ws / "topics" / "psc-test" / "papers" / "p1.md").write_text(
                "# SCAPS-1D Analysis of BaZrS3\nYear: 2026\n\nWe model BaZrS3 chalcogenide solar cells in SCAPS-1D.\n",
                encoding="utf-8",
            )
            spec_file = ws / "spec.json"
            spec_file.write_text(
                json.dumps(
                    [
                        {
                            "id": "C1",
                            "title": "Bayesian Process-Window Design of BaZrS3",
                            "groups": [
                                "Sim: scaps-1d",
                                "Absorber: bazrs3 | chalcogenide",
                                "RobustBO: bayesian optimization | cvar",
                            ],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            rc = main(
                [
                    "--workspace",
                    str(ws),
                    "novelty",
                    "--spec",
                    str(spec_file),
                    "--all-topics",
                    "--offline",
                    "--output",
                    "test-novelty",
                ]
            )
            self.assertEqual(rc, 0)
            out_json = json.loads((ws / "comparisons" / "test-novelty.json").read_text(encoding="utf-8"))
            cand = out_json["candidates"][0]
            self.assertEqual(cand["exact_collision_count"], 0)
            self.assertEqual(cand["near_neighbor_count"], 1)
            # Only 1 paper checked -> MUST be classified Unverified with low evidence confidence
            self.assertEqual(cand["status"], "Unverified")
            self.assertEqual(cand["assessment_dimensions"]["evidence_confidence"], "low")


if __name__ == "__main__":
    unittest.main()
