"""End-to-end CLI tests (offline, mocked network) for `get-this-paper` (`gtp`)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from get_this_paper.cli import main
from get_this_paper.models import AccessCandidate, PaperQuery, ProviderOutcome, ResolutionResult


def _dummy_result(raw: str, *, found: bool = True) -> ResolutionResult:
    q = PaperQuery(raw_input=raw, doi=raw if raw.startswith("10.") else None, title=f"Paper {raw}")
    cand = (
        AccessCandidate(
            provider="unpaywall",
            url="https://repo.example.org/paper.pdf",
            url_type="pdf",
            oa_status="green",
            version="acceptedVersion",
            repository_name="Example Institutional Repo",
            is_direct_pdf=True,
            score=75,
        )
        if found
        else None
    )
    return ResolutionResult(
        query=q,
        oa_found=found,
        best_candidate=cand,
        candidates=[cand] if cand else [],
        provider_outcomes=[ProviderOutcome(provider="unpaywall", status="found" if found else "not_found")],
        author_request_draft=None if found else "Subject: Request for copy",
    )


class TestCli(unittest.TestCase):
    def test_catalog_cli_json_output(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["catalog", "--category", "oa_resolvers_and_aggregators", "--limit", "5", "--json"])
        self.assertEqual(rc, 0)
        rows = json.loads(buf.getvalue())
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["category"] == "oa_resolvers_and_aggregators" for r in rows))

    def test_resolve_cli_saves_json_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "dossier.json"
            out_md = Path(tmpdir) / "dossier.md"
            buf = io.StringIO()
            with mock.patch("get_this_paper.cli.resolve_paper", return_value=_dummy_result("10.1038/nature14539")):
                with redirect_stdout(buf):
                    rc = main(
                        [
                            "resolve",
                            "10.1038/nature14539",
                            "--save-json",
                            str(out_json),
                            "--save-md",
                            str(out_md),
                        ]
                    )
            self.assertEqual(rc, 0)
            self.assertIn("LEGAL OPEN ACCESS FOUND", buf.getvalue())
            self.assertTrue(out_json.exists())
            self.assertTrue(out_md.exists())
            saved = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertTrue(saved["oa_found"])

    def test_batch_cli_with_rgf_topic_and_txt_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            topic_dir = Path(tmpdir) / "topics" / "demo-topic"
            (topic_dir / "fetched").mkdir(parents=True)
            (topic_dir / "fetched" / "papers.json").write_text(
                json.dumps(
                    [
                        {"doi": "10.1000/oa-one", "title": "Paper One", "has_full_text": False},
                        {"doi": "10.1000/already-local", "title": "Paper Two", "has_full_text": True},
                    ]
                ),
                encoding="utf-8",
            )
            out_json = Path(tmpdir) / "batch.json"
            buf = io.StringIO()
            with mock.patch(
                "get_this_paper.cli.resolve_paper",
                side_effect=lambda raw, **kw: _dummy_result(raw, found=True),
            ):
                with redirect_stdout(buf):
                    rc = main(
                        [
                            "batch",
                            "--rgf-topic",
                            str(topic_dir),
                            "--only-missing-pdf",
                            "--output-json",
                            str(out_json),
                        ]
                    )
            self.assertEqual(rc, 0)
            summary = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(summary["total"], 1)
            self.assertEqual(summary["legal_oa_found"], 1)

    def test_doctor_cli(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["doctor"])
        self.assertEqual(rc, 0)
        self.assertIn("get-this-paper v", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
