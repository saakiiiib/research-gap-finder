"""Unit tests for the legal Route Ladder resolver, ranking, institutional links, and author drafts."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from get_this_paper.models import AccessCandidate
from get_this_paper.reporting import filter_github_catalog, load_github_catalog
from get_this_paper.resolver import (
    build_author_request_draft,
    build_institutional_links,
    parse_paper_input,
    rank_and_deduplicate_candidates,
    resolve_paper,
)


class TestResolverLogic(unittest.TestCase):
    def test_parse_paper_input_variants(self) -> None:
        q_doi = parse_paper_input("https://doi.org/10.1038/nature14539")
        self.assertEqual(q_doi.doi, "10.1038/nature14539")
        self.assertIsNone(q_doi.title)

        q_arxiv_doi = parse_paper_input("10.48550/arXiv.1706.03762")
        self.assertEqual(q_arxiv_doi.doi, "10.48550/arxiv.1706.03762")
        self.assertEqual(q_arxiv_doi.arxiv_id, "1706.03762")

        q_arxiv = parse_paper_input("https://arxiv.org/abs/2312.10997v2")
        self.assertEqual(q_arxiv.arxiv_id, "2312.10997")

        q_pmc = parse_paper_input("PMC1234567")
        self.assertEqual(q_pmc.pmcid, "PMC1234567")

        q_title = parse_paper_input("Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks")
        self.assertEqual(q_title.title, "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks")

    def test_ranking_prefers_published_pdf_over_preprint_and_landing_page(self) -> None:
        c_landing = AccessCandidate(
            provider="unpaywall",
            url="https://hal.science/hal-04206682",
            url_type="landing_page",
            oa_status="green",
            version="submittedVersion",
            is_direct_pdf=False,
        )
        c_preprint_pdf = AccessCandidate(
            provider="arxiv",
            url="https://arxiv.org/pdf/1706.03762.pdf",
            url_type="pdf",
            oa_status="preprint",
            version="submittedVersion",
            is_direct_pdf=True,
        )
        c_published_pdf = AccessCandidate(
            provider="europepmc",
            url="https://europepmc.org/articles/PMC1234567?pdf=render",
            url_type="pdf",
            oa_status="gold",
            version="publishedVersion",
            license="cc-by",
            is_direct_pdf=True,
        )
        c_dup = AccessCandidate(
            provider="openalex",
            url="https://arxiv.org/pdf/1706.03762.pdf/",
            url_type="pdf",
            oa_status="green",
            version="unknown",
            is_direct_pdf=True,
        )
        ranked = rank_and_deduplicate_candidates([c_landing, c_preprint_pdf, c_published_pdf, c_dup])
        self.assertEqual(len(ranked), 3)
        self.assertEqual(ranked[0].provider, "europepmc")
        self.assertEqual(ranked[1].provider, "arxiv")
        self.assertEqual(ranked[2].provider, "unpaywall")

    def test_institutional_links_and_author_draft(self) -> None:
        q = parse_paper_input("10.1038/nature14539")
        q.title = "Deep learning"
        q.authors = ["Yann LeCun", "Yoshua Bengio", "Geoffrey Hinton"]
        q.year = 2015
        q.venue = "Nature"

        links = build_institutional_links(
            q,
            ezproxy_prefix="https://ezproxy.myuniv.edu/login?url=",
            openurl_base="https://resolver.myuniv.edu/openurl",
        )
        self.assertEqual(len(links), 2)
        self.assertIn("ezproxy.myuniv.edu/login?url=https%3A%2F%2Fdoi.org%2F10.1038%2Fnature14539", links[0].url)
        self.assertIn("rft_id=info%3Adoi%2F10.1038%2Fnature14539", links[1].url)

        draft = build_author_request_draft(q)
        self.assertIn("Dear Dr. Yann LeCun", draft)
        self.assertIn("Author Accepted Manuscript", draft)
        self.assertIn("10.1038/nature14539", draft)

    def test_resolve_paper_chains_cross_enrichment_and_download(self) -> None:
        def fake_crossref(query, *, timeout=18.0):
            query.title = "Paywalled Conference Paper"
            query.authors = ["Ada Lovelace"]
            query.publisher = "Elsevier BV"
            return [], ["Elsevier TDM hint"], "Enriched via Crossref"

        def fake_unpaywall(query, *, email=None, timeout=18.0):
            return [], "Closed in Unpaywall"

        def fake_arxiv(query, *, timeout=20.0):
            self.assertEqual(query.title, "Paywalled Conference Paper")
            return (
                [
                    AccessCandidate(
                        provider="arxiv",
                        url="https://arxiv.org/pdf/2401.99999.pdf",
                        url_type="pdf",
                        oa_status="preprint",
                        version="submittedVersion",
                        host_type="preprint",
                        repository_name="arXiv",
                        is_direct_pdf=True,
                    )
                ],
                "Matched arXiv preprint by title",
            )

        def fake_download(url, dest_path, timeout=30.0):
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            dest_path.write_bytes(b"%PDF-1.4\n%fake\n")
            return dest_path, url

        with tempfile.TemporaryDirectory() as tmpdir:
            with (
                mock.patch("get_this_paper.resolver.resolve_crossref", side_effect=fake_crossref),
                mock.patch("get_this_paper.resolver.resolve_unpaywall", side_effect=fake_unpaywall),
                mock.patch("get_this_paper.resolver.resolve_arxiv", side_effect=fake_arxiv),
                mock.patch("get_this_paper.resolver.download_legal_oa_pdf", side_effect=fake_download),
            ):
                res = resolve_paper(
                    "10.1016/j.example.2024.0001",
                    providers=["crossref", "unpaywall", "arxiv"],
                    download_dir=Path(tmpdir),
                )
            self.assertTrue(res.oa_found)
            self.assertIsNotNone(res.best_candidate)
            self.assertEqual(res.best_candidate.provider, "arxiv")
            self.assertIsNotNone(res.downloaded_pdf_path)
            self.assertTrue(Path(res.downloaded_pdf_path).exists())
            self.assertEqual(res.tdm_hints, ["Elsevier TDM hint"])

    def test_curated_github_catalog_loads_and_filters_cleanly(self) -> None:
        catalog = load_github_catalog()
        self.assertGreaterEqual(catalog["total_repositories"], 40)
        py_fetchers = filter_github_catalog(
            catalog, category="route_ladder_and_oa_fetchers", language="Python"
        )
        names = {r["full_name"] for r in py_fetchers}
        self.assertIn("drpwchen/paper-fetch", names)
        self.assertIn("fermionoid/paper-fetcher", names)


if __name__ == "__main__":
    unittest.main()
