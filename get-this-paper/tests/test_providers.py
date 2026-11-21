"""Unit tests for legal paper-access provider parsers and identifier normalizers."""

from __future__ import annotations

import unittest

from get_this_paper.http_client import (
    extract_citation_pdf_url,
    normalize_arxiv_id,
    normalize_doi,
    normalize_pmcid,
    title_similarity,
)
from get_this_paper.models import PaperQuery
from get_this_paper.providers.arxiv import parse_arxiv_feed
from get_this_paper.providers.core import parse_core_results
from get_this_paper.providers.crossref import parse_crossref_message
from get_this_paper.providers.doaj import parse_doaj_payload
from get_this_paper.providers.europepmc import parse_europepmc_result
from get_this_paper.providers.open_access_button import parse_oabutton_payload
from get_this_paper.providers.openaire import parse_openaire_payload
from get_this_paper.providers.openalex import parse_openalex_work
from get_this_paper.providers.semantic_scholar import parse_semantic_scholar_paper
from get_this_paper.providers.unpaywall import parse_unpaywall_payload


class TestNormalizersAndHtmlParser(unittest.TestCase):
    def test_identifier_normalization(self) -> None:
        self.assertEqual(normalize_doi("https://doi.org/10.1038/NATURE14539."), "10.1038/nature14539")
        self.assertEqual(normalize_doi("doi: 10.1145/3292500.3330919"), "10.1145/3292500.3330919")
        self.assertEqual(normalize_arxiv_id("https://arxiv.org/pdf/2312.10997v2.pdf"), "2312.10997")
        self.assertEqual(normalize_arxiv_id("arXiv:cs/0112017v1"), "cs/0112017")
        self.assertEqual(normalize_pmcid("pmc1234567"), "PMC1234567")

    def test_extract_citation_pdf_url_resolves_relative_links(self) -> None:
        html = '<html><head><meta name="citation_pdf_url" content="/hal-04206682/document"></head></html>'
        pdf = extract_citation_pdf_url(html, "https://hal.science/hal-04206682")
        self.assertEqual(pdf, "https://hal.science/hal-04206682/document")

    def test_title_similarity(self) -> None:
        self.assertEqual(title_similarity("Deep Learning!", "deep learning"), 1.0)
        self.assertGreaterEqual(
            title_similarity("Attention Is All You Need", "Attention is all you need"), 0.99
        )
        self.assertLess(title_similarity("Deep Learning", "Quantum Gravity in 4D"), 0.2)


class TestProviderParsers(unittest.TestCase):
    def test_unpaywall_parser_extracts_pdf_and_landing_page(self) -> None:
        q = PaperQuery(raw_input="10.1038/nature14539", doi="10.1038/nature14539")
        payload = {
            "title": "Deep learning",
            "year": 2015,
            "journal_name": "Nature",
            "oa_status": "green",
            "best_oa_location": {
                "is_best": True,
                "version": "acceptedVersion",
                "host_type": "repository",
                "repository_institution": "HAL",
                "license": "cc-by",
                "url_for_pdf": "https://hal.science/hal-04206682/document",
                "url_for_landing_page": "https://hal.science/hal-04206682",
            },
            "oa_locations": [],
        }
        cands = parse_unpaywall_payload(q, payload)
        self.assertEqual(len(cands), 2)
        self.assertTrue(cands[0].is_direct_pdf)
        self.assertEqual(cands[0].version, "acceptedVersion")
        self.assertEqual(q.title, "Deep learning")

    def test_openalex_parser_enriches_arxiv_and_pmcid(self) -> None:
        q = PaperQuery(raw_input="10.1145/12345", doi="10.1145/12345")
        work = {
            "display_name": "Graph Retrieval",
            "publication_year": 2024,
            "ids": {"pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9999999"},
            "open_access": {"is_oa": True, "oa_status": "green", "oa_url": "https://arxiv.org/pdf/2401.12345.pdf"},
            "locations": [
                {
                    "is_oa": True,
                    "version": "submittedVersion",
                    "pdf_url": "https://arxiv.org/pdf/2401.12345.pdf",
                    "landing_page_url": "https://arxiv.org/abs/2401.12345",
                    "source": {"display_name": "arXiv", "type": "repository"},
                }
            ],
        }
        cands = parse_openalex_work(q, work)
        self.assertEqual(q.arxiv_id, "2401.12345")
        self.assertEqual(q.pmcid, "PMC9999999")
        self.assertGreaterEqual(len(cands), 2)

    def test_europepmc_filters_out_subscription_links(self) -> None:
        q = PaperQuery(raw_input="10.1038/nature14539", doi="10.1038/nature14539")
        item = {
            "pmcid": "PMC5555555",
            "isOpenAccess": "Y",
            "fullTextUrlList": {
                "fullTextUrl": [
                    {
                        "availability": "Subscription required",
                        "availabilityCode": "S",
                        "documentStyle": "doi",
                        "site": "DOI",
                        "url": "https://doi.org/10.1038/nature14539",
                    },
                    {
                        "availability": "Open access",
                        "availabilityCode": "OA",
                        "documentStyle": "pdf",
                        "site": "Europe_PMC",
                        "url": "https://europepmc.org/backend/ptpmcrender.fcgi?accid=PMC5555555&blobtype=pdf",
                    },
                ]
            },
        }
        cands = parse_europepmc_result(q, item)
        urls = [c.url for c in cands]
        self.assertNotIn("https://doi.org/10.1038/nature14539", urls)
        self.assertIn("https://europepmc.org/articles/PMC5555555?pdf=render", urls)
        self.assertIn("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5555555/fullTextXML", urls)

    def test_semantic_scholar_cross_links_arxiv_and_acl(self) -> None:
        q = PaperQuery(raw_input="10.18653/v1/2020.acl-main.1", doi="10.18653/v1/2020.acl-main.1")
        item = {
            "title": "Demo ACL Paper",
            "year": 2020,
            "isOpenAccess": True,
            "openAccessPdf": {"url": "https://aclanthology.org/2020.acl-main.1.pdf", "status": "GOLD"},
            "externalIds": {"ArXiv": "2005.00001", "ACL": "2020.acl-main.1"},
        }
        cands = parse_semantic_scholar_paper(q, item)
        self.assertEqual(q.arxiv_id, "2005.00001")
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0].url, "https://aclanthology.org/2020.acl-main.1.pdf")

    def test_arxiv_title_matching_rejects_unrelated_preprint(self) -> None:
        xml = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
          <entry>
            <id>http://arxiv.org/abs/1706.03762v7</id>
            <title>Attention Is All You Need</title>
            <published>2017-06-12T00:00:00Z</published>
            <author><name>Ashish Vaswani</name></author>
            <link title="pdf" href="http://arxiv.org/pdf/1706.03762v7"/>
          </entry>
        </feed>"""
        q_match = PaperQuery(raw_input="Attention Is All You Need", title="Attention Is All You Need")
        cands = parse_arxiv_feed(xml, q_match, require_title_match=True)
        self.assertEqual(len(cands), 2)
        self.assertEqual(cands[0].url, "https://arxiv.org/pdf/1706.03762v7.pdf")

        q_miss = PaperQuery(raw_input="Totally Different Paper", title="Totally Different Paper")
        self.assertEqual(parse_arxiv_feed(xml, q_miss, require_title_match=True), [])

        # Same title but different known authors must be rejected (guards short generic titles)
        q_wrong_author = PaperQuery(
            raw_input="Attention Is All You Need",
            title="Attention Is All You Need",
            authors=["Jane Doe", "John Smith"],
        )
        self.assertEqual(parse_arxiv_feed(xml, q_wrong_author, require_title_match=True), [])

        # Same title with overlapping author surname is accepted
        q_right_author = PaperQuery(
            raw_input="Attention Is All You Need",
            title="Attention Is All You Need",
            authors=["Vaswani, Ashish"],
        )
        self.assertEqual(len(parse_arxiv_feed(xml, q_right_author, require_title_match=True)), 2)

    def test_crossref_core_openaire_doaj_oabutton_parsers(self) -> None:
        q = PaperQuery(raw_input="10.1016/j.demo.2024.01", doi="10.1016/j.demo.2024.01")
        cr_cands, hints = parse_crossref_message(
            q,
            {
                "DOI": "10.1016/j.demo.2024.01",
                "title": ["Demo Elsevier Paper"],
                "publisher": "Elsevier BV",
                "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
                "link": [
                    {
                        "URL": "https://api.elsevier.com/content/article/PII:S0000",
                        "content-type": "text/xml",
                        "intended-application": "text-mining",
                    },
                    {
                        "URL": "https://example.org/open.pdf",
                        "content-type": "application/pdf",
                        "intended-application": "vor",
                    },
                ],
            },
        )
        self.assertEqual(len(cr_cands), 1)
        self.assertTrue(any("Elsevier" in h for h in hints))

        core_cands = parse_core_results(
            q,
            {
                "results": [
                    {
                        "doi": None,
                        "title": "Unrelated Thesis That Only Cites Target DOI",
                        "downloadUrl": "https://thesis.example.edu/unrelated.pdf",
                        "sourceFulltextUrls": ["Citation text with spaces https://example.org/x.pdf"],
                    },
                    {
                        "doi": "10.1016/j.demo.2024.01",
                        "title": "Demo Elsevier Paper",
                        "downloadUrl": "https://core.ac.uk/download/pdf/12345.pdf",
                        "sourceFulltextUrls": ["Dirty reference string https://bad.example/ref.pdf"],
                        "dataProviders": [{"name": "MIT DSpace"}],
                    },
                ]
            },
        )
        self.assertEqual(len(core_cands), 1)
        self.assertEqual(core_cands[0].repository_name, "MIT DSpace")
        self.assertEqual(core_cands[0].url, "https://core.ac.uk/download/pdf/12345.pdf")

        oaire_cands = parse_openaire_payload(
            q,
            {
                "results": [
                    {
                        "bestAccessRight": {"label": "OPEN"},
                        "instances": [
                            {
                                "accessRight": {"label": "OPEN"},
                                "hostedBy": {"value": "HAL"},
                                "urls": ["https://doi.org/10.1016/j.demo.2024.01", "https://hal.science/hal-12345"],
                            }
                        ],
                    }
                ]
            },
        )
        self.assertEqual([c.url for c in oaire_cands], ["https://hal.science/hal-12345"])

        doaj_cands = parse_doaj_payload(
            q,
            {
                "results": [
                    {
                        "bibjson": {
                            "journal": {"title": "PLOS ONE", "license": [{"type": "CC BY"}]},
                            "link": [{"type": "fulltext", "content_type": "PDF", "url": "https://journals.plos.org/paper.pdf"}],
                        }
                    }
                ]
            },
        )
        self.assertEqual(len(doaj_cands), 1)
        self.assertEqual(doaj_cands[0].oa_status, "gold")

        oab_cands = parse_oabutton_payload({"url": "https://repo.edu/paper.pdf", "version": "acceptedVersion"})
        self.assertEqual(len(oab_cands), 1)
        self.assertTrue(oab_cands[0].is_direct_pdf)


if __name__ == "__main__":
    unittest.main()
