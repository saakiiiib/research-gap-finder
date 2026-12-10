"""Comprehensive v0.3.0 tests for deduplication, pagination, false-match guards,
already-solved checks, API failures, and optional research profiles.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from research_gap_finder.analyzers.coverage_matrix import build_coverage_matrix, classify_pattern_in_paper, compile_phrase_pattern
from research_gap_finder.analyzers.evaluation_gaps import analyze_evaluation_gaps
from research_gap_finder.analyzers.explicit_gaps import analyze_explicit_gaps
from research_gap_finder.analyzers.novelty import audit_candidates_novelty
from research_gap_finder.analyzers.pipeline import run_gap_pipeline
from research_gap_finder.cli import main
from research_gap_finder.models import Paper, TopicConfig
from research_gap_finder.profiles import load_profile
from research_gap_finder.reporting.markdown_report import render_gap_report_markdown, render_novelty_audit_markdown
from research_gap_finder.sources import fetch_from_sources_detailed
from research_gap_finder.sources.arxiv import search_arxiv
from research_gap_finder.sources.base import SourceFetchError, deduplicate_papers, http_get_bytes
from research_gap_finder.sources.crossref import search_crossref
from research_gap_finder.sources.openalex import search_openalex


class TestV03AccuracyAndResilience(unittest.TestCase):
    # 1. Duplicate detection with chemical subscripts, dashes, DOI, and arXiv IDs
    def test_deduplication_handles_unicode_chemical_formulas_and_punctuation(self) -> None:
        p1 = Paper(
            paper_id="oa-1",
            title="A Numerical Study of CH₃NH₃SnI₃ and Cs₂AgBiBr₆ Solar Cells",
            year=2025,
            source="openalex",
            abstract="Short abstract.",
        )
        p2 = Paper(
            paper_id="cr-1",
            title="Numerical Study of CH3NH3SnI3 and Cs2AgBiBr6 Solar Cells:",
            year=2025,
            doi="10.1000/formula.1",
            source="crossref",
            abstract="A much richer abstract describing CH3NH3SnI3 and Cs2AgBiBr6 numerical modeling.",
        )
        p3 = Paper(
            paper_id="ax-1",
            title="Different Title Version of Same Preprint",
            year=2025,
            doi="https://doi.org/10.1000/FORMULA.1",
            arxiv_id="2503.00123v2",
            source="arxiv",
            has_full_text=True,
            full_text="Full text content.",
        )
        merged = deduplicate_papers([p1, p2, p3])
        self.assertEqual(len(merged), 1)
        self.assertTrue(merged[0].has_full_text)
        self.assertEqual(merged[0].arxiv_id, "2503.00123v2")
        self.assertIn("much richer abstract", merged[0].abstract)

    # 2. Pagination across OpenAlex, Crossref, and arXiv + search-log provenance
    def test_openalex_crossref_and_arxiv_pagination(self) -> None:
        big_oa_pages = [
            {"results": [{"id": f"https://openalex.org/W{i}", "display_name": f"OA Paper {i}", "publication_year": 2025, "type": "article"} for i in range(100)]},
            {"results": [{"id": f"https://openalex.org/W{i}", "display_name": f"OA Paper {i}", "publication_year": 2025, "type": "article"} for i in range(100, 102)]},
        ]
        with patch("research_gap_finder.sources.openalex.http_get_json", side_effect=big_oa_pages) as mock_oa:
            res_oa = search_openalex("perovskite", limit=102, doc_types=["article"])
            self.assertEqual(len(res_oa), 102)
            self.assertEqual(mock_oa.call_count, 2)
            self.assertEqual(res_oa[0].doc_type, "article")

        cr_pages = [
            {"message": {"items": [{"DOI": f"10.1000/cr.{i}", "title": [f"CR Paper {i}"], "type": "journal-article"} for i in range(100)]}},
            {"message": {"items": [{"DOI": "10.1000/cr.100", "title": ["CR Paper 100"], "type": "journal-article"}]}},
        ]
        with patch("research_gap_finder.sources.crossref.http_get_json", side_effect=cr_pages) as mock_cr:
            res_cr = search_crossref("perovskite", limit=101, doc_types=["article"])
            self.assertEqual(len(res_cr), 101)
            self.assertEqual(mock_cr.call_count, 2)
            self.assertIn("offset=100", mock_cr.call_args_list[1].args[0])

        res_ax_skip = search_arxiv("perovskite", limit=5, doc_types=["article"])
        self.assertEqual(res_ax_skip, [])

        # Verify `rgf fetch` records search provenance in search-log.json and embeds it in gap-report.json
        fake_paper = Paper(
            paper_id="oa-log-1",
            title="Search Provenance Test Paper",
            year=2025,
            source="openalex",
            doc_type="article",
            abstract="Long-term stability remains an open problem across studies.",
        )
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            with patch.dict("research_gap_finder.sources.SOURCE_REGISTRY", {"openalex": lambda **kw: [fake_paper]}, clear=False):
                rc = main(["--workspace", str(ws), "scan", "prov-test", "--query", "test query", "--sources", "openalex", "--doc-types", "article"])
                self.assertEqual(rc, 0)
            log_path = ws / "topics" / "prov-test" / "fetched" / "search-log.json"
            self.assertTrue(log_path.is_file())
            log_entries = json.loads(log_path.read_text(encoding="utf-8"))
            self.assertEqual(log_entries[0]["query"], "test query")
            self.assertEqual(log_entries[0]["sources_succeeded"], ["openalex"])
            rep_json = json.loads((ws / "topics" / "prov-test" / "reports" / "gap-report.json").read_text(encoding="utf-8"))
            self.assertEqual(len(rep_json["search_provenance"]), 1)

    # 3. False keyword matches: background/intro/reference mention vs actual usage + chemistry phrasing
    def test_distinguishes_used_method_from_background_mention_and_references(self) -> None:
        paper_bg_only = Paper(
            paper_id="bg1",
            title="Optimization of MASnI3 Solar Cells Under AM1.5G Illumination",
            year=2026,
            has_full_text=True,
            sections={
                "abstract": "We optimize MASnI3 solar cells under AM1.5G illumination using SCAPS-1D and fine-tuning the bandgap.",
                "introduction": "Prior studies have explored indoor photovoltaics and bismuth absorbers such as Cs2AgBiBr6 [12].",
                "methodology": "All simulations of MASnI3 were carried out under standard AM1.5G spectrum in SCAPS-1D.",
                "references": "Doe et al. (2024). Invertible neural networks for indoor Cs2AgBiBr6 solar cells.",
            },
        )
        role_indoor, secs_indoor = classify_pattern_in_paper(paper_bg_only, [compile_phrase_pattern("indoor")])
        self.assertEqual(role_indoor, "mentioned_only")
        self.assertEqual(secs_indoor, ["introduction"])

        role_masni, _ = classify_pattern_in_paper(paper_bg_only, [compile_phrase_pattern("MASnI3")])
        self.assertEqual(role_masni, "used")

        # Reference-only term must return "none"
        role_inv, _ = classify_pattern_in_paper(paper_bg_only, [compile_phrase_pattern("invertible neural")])
        self.assertEqual(role_inv, "none")

        # Chemistry "fine-tuning the bandgap" must NOT trigger LLM Fine-Tuning in coverage matrix
        matrix, _ = build_coverage_matrix([paper_bg_only])
        self.assertNotIn("Fine-Tuning / LoRA / PEFT", matrix.methods)

        # In novelty audit, background-mention-only paper MUST NOT be counted as a direct collision!
        specs = [
            {
                "id": "INDOOR-01",
                "title": "Lead-Free Indoor Bismuth Solar Cells in SCAPS-1D",
                "groups": [
                    "Sim: scaps-1d",
                    "Bi: cs2agbibr6 | bismuth",
                    "Indoor: indoor photovoltaic | indoor",
                ],
            }
        ]
        report = audit_candidates_novelty(specs, base_papers=[paper_bg_only], live_fetch=False)
        cand = report.candidates[0]
        self.assertEqual(cand.exact_collision_count, 0)
        self.assertEqual(cand.mention_only_collision_count, 1)
        self.assertEqual(cand.mention_only_matches[0].mention_only_groups, ["Bi", "Indoor"])

    # 4. Already-solved older limitation superseded by newer papers
    def test_detects_older_limitation_addressed_by_newer_papers(self) -> None:
        old_paper = Paper(
            paper_id="old-2021",
            title="Grid Sampling Surrogates for Drift-Diffusion Cells",
            authors=["A. Old"],
            year=2021,
            has_full_text=True,
            sections={
                "limitations": (
                    "A key limitation of our surrogate model is that uniform grid sampling fails to generalize "
                    "to off-grid Latin hypercube parameter combinations."
                )
            },
        )
        newer_1 = Paper(
            paper_id="new-2024",
            title="Latin Hypercube Surrogate Generalization",
            authors=["B. Newer"],
            year=2024,
            has_full_text=True,
            sections={
                "abstract": (
                    "Our framework overcomes uniform grid sampling failures and successfully generalizes to "
                    "off-grid Latin hypercube parameter combinations with low error."
                )
            },
        )
        newer_2 = Paper(
            paper_id="new-2025",
            title="Adaptive Off-Grid Surrogate Calibration",
            authors=["C. Latest"],
            year=2025,
            has_full_text=True,
            sections={
                "conclusion": (
                    "This study resolves the uniform grid sampling generalization bottleneck for off-grid "
                    "Latin hypercube parameter combinations across five device stacks."
                )
            },
        )

        gaps = analyze_explicit_gaps([old_paper, newer_1, newer_2])
        lim_gaps = [g for g in gaps if g.category == "explicit_limitation"]
        self.assertTrue(len(lim_gaps) >= 1)
        target_gap = lim_gaps[0]
        self.assertEqual(target_gap.status, "Already addressed")
        resolutions = target_gap.metadata.get("potential_later_resolutions", [])
        self.assertEqual(len(resolutions), 2)

    # 5. Failed API requests, partial source failures, and HTTP 429 retry handling
    def test_partial_source_failure_and_http_429_handling(self) -> None:
        fake_paper = Paper(paper_id="oa-ok", title="Working OpenAlex Paper", year=2025, source="openalex")

        def ok_source(**kwargs):
            return [fake_paper]

        def failing_source(**kwargs):
            raise SourceFetchError("HTTP 429 rate-limited by upstream")

        with patch.dict(
            "research_gap_finder.sources.SOURCE_REGISTRY",
            {"openalex": ok_source, "crossref": failing_source},
            clear=False,
        ):
            papers, rec = fetch_from_sources_detailed("test query", sources=["openalex", "crossref"], limit_per_source=5)
            self.assertEqual(len(papers), 1)
            self.assertEqual(rec.sources_succeeded, ["openalex"])
            self.assertIn("crossref", rec.sources_failed)
            self.assertTrue(any("crossref" in w for w in rec.warnings))

        # Test HTTP 429 Retry-After exhaustion raises SourceFetchError cleanly without crashing
        err_429 = urllib.error.HTTPError(
            url="https://example.org/api",
            code=429,
            msg="Too Many Requests",
            hdrs={"Retry-After": "0.01"},
            fp=io.BytesIO(b""),
        )
        with patch("urllib.request.urlopen", side_effect=err_429), patch("time.sleep"):
            with self.assertRaises(SourceFetchError):
                http_get_bytes("https://example.org/api", retries=1)

    # 6. Optional domain profile keeps general core clean while extending domain detection
    def test_optional_photovoltaics_profile_keeps_core_general(self) -> None:
        pv_papers = [
            Paper(
                paper_id=f"pv-{i}",
                title=f"SCAPS-1D Simulation of Cs₂AgBiBr₆ Lead-Free Solar Cell {i}",
                year=2025,
                has_full_text=True,
                sections={
                    "abstract": "We simulate Cs₂AgBiBr₆ double perovskite solar cells in SCAPS-1D.",
                    "limitations": "High interface recombination and band alignment mismatch limit Voc.",
                },
            )
            for i in range(6)
        ]
        # Core without profile should NOT include PV-specific rigor key or PV profile custom methods
        core_report = run_gap_pipeline(pv_papers, "pv-core", "PV Core", config=TopicConfig(slug="pv-core", name="PV Core"))
        self.assertNotIn("pv_physical_limits", core_report.evaluation_audit.get("rates", {}))
        self.assertIsNone(core_report.profile_used)

        # With optional photovoltaics profile, PV rigor check, facet, and Unicode Cs2AgBiBr6 matching activate
        repo_root = Path(__file__).resolve().parents[1]
        pv_profile = load_profile("photovoltaics", workspace_root=repo_root)
        self.assertIsNotNone(pv_profile)
        prof_report = run_gap_pipeline(
            pv_papers,
            "pv-prof",
            "PV Profiled",
            config=TopicConfig(slug="pv-prof", name="PV Profiled", profile="photovoltaics"),
            profile=pv_profile,
        )
        self.assertEqual(prof_report.profile_used, "photovoltaics")
        self.assertIn("pv_physical_limits", prof_report.evaluation_audit.get("rates", {}))
        self.assertEqual(prof_report.coverage_matrix.context_support.get("Lead-Free Bi/Sb/Chalcogenide"), 6)
        self.assertTrue(any(g.facet == "Device Physics & Operational Stability" for g in prof_report.gaps))

        # Check rendered markdown separates Confirmed Facts from Interpretations and avoids hype words
        md = render_gap_report_markdown(prof_report)
        self.assertIn("Corpus & Search Provenance (Confirmed Facts)", md)
        self.assertNotIn("100% novel", md.lower())

        # Verify `rgf profiles` CLI works
        self.assertEqual(main(["--workspace", str(repo_root), "profiles"]), 0)


if __name__ == "__main__":
    unittest.main()
