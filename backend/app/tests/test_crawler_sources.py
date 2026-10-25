import asyncio

import pytest

from app.services.references import crawler_sources
from app.services.references.crawler_sources import (
    OpenAlexCrawlerService,
    SemanticScholarCrawlerService,
    _paper_from_semantic_scholar,
    ArxivCrawlerService,
    GoogleScholarCrawlerService,
    IEEECrawlerService,
    ScopusCrawlerService,
    SpringerCrawlerService,
    merge_doi_results,
)


@pytest.mark.parametrize(
    ("service", "setting_name"),
    [
        (ScopusCrawlerService, "scopus_api_key"),
        (IEEECrawlerService, "ieee_xplore_api_key"),
        (GoogleScholarCrawlerService, "serpapi_api_key"),
        (SpringerCrawlerService, "springer_api_key"),
    ],
)
def test_optional_connector_without_key_returns_no_fabricated_results(
    monkeypatch: pytest.MonkeyPatch,
    service: type,
    setting_name: str,
) -> None:
    monkeypatch.setattr(crawler_sources.settings, setting_name, None)

    assert asyncio.run(service.search("hallucination detection", limit=5)) == []


def test_merge_doi_results_keeps_cross_source_provenance() -> None:
    result = merge_doi_results(
        {
            "status": "valid",
            "source_db": "Crossref",
            "doi": "10.1000/example",
            "title": "A verified work",
            "authors": ["A. Author"],
            "evidence_json": {"registry": "crossref"},
        },
        {
            "status": "valid",
            "source_db": "OpenAlex",
            "doi": "10.1000/example",
            "pdf_url": "https://example.test/work.pdf",
            "evidence_json": {"openalex_id": "W1"},
        },
    )

    assert result["status"] == "valid"
    assert result["source_db"] == "Crossref/OpenAlex/Unpaywall"
    assert result["evidence_json"] == {
        "crossref": {"registry": "crossref"},
        "openalex": {"openalex_id": "W1"},
    }


def test_merge_doi_results_marks_external_failure_retryable() -> None:
    result = merge_doi_results(
        {"status": "error", "source_db": "Crossref", "message": "timeout"},
        {"status": "invalid", "source_db": "OpenAlex", "message": "not found"},
        {"status": "error", "source_db": "Unpaywall", "message": "unavailable"},
    )

    assert result["status"] == "error"
    assert "Retry later or route for human review" in result["message"]
    assert result["evidence_json"]["crossref"]["status"] == "error"
    assert result["evidence_json"]["openalex"]["status"] == "invalid"


def test_springer_record_maps_open_access_pdf_only() -> None:
    record = {
        "title": "Human-in-the-loop verification",
        "doi": "10.1007/example",
        "creators": [{"creator": "Author, A."}],
        "publicationName": "AI and Ethics",
        "publicationDate": "2024-03-01",
        "openaccess": "false",
        "url": [
            {"format": "html", "value": "https://link.springer.com/article/10.1007/example"},
            {"format": "pdf", "value": "https://link.springer.com/content/pdf/10.1007/example.pdf"},
        ],
    }
    paper = crawler_sources._paper_from_springer_record(record)
    assert paper["source_db"] == "Springer Nature"
    assert paper["year"] == 2024
    assert paper["authors"] == ["Author, A."]
    # Paywalled: the PDF link is not offered as a full-text candidate.
    assert paper["pdf_url"] is None
    assert paper["landing_page_url"].startswith("https://link.springer.com/article/")

    record["openaccess"] = "true"
    assert crawler_sources._paper_from_springer_record(record)["pdf_url"].endswith(".pdf")


def test_submission_crawl_adds_keyed_sources_only_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services.references import submission_crawler

    for name in ("ieee_xplore_api_key", "springer_api_key", "scopus_api_key", "serpapi_api_key"):
        monkeypatch.setattr(submission_crawler.settings, name, "")
    keyless = submission_crawler._active_sources()
    assert ArxivCrawlerService.search in keyless
    assert SemanticScholarCrawlerService.search in keyless
    assert len(keyless) == 4
    # Existence checks must not be limited to open-access OpenAlex records.
    openalex = next(source for source in keyless if getattr(source, "func", None) == OpenAlexCrawlerService.search)
    assert openalex.keywords == {"open_access_only": False}

    monkeypatch.setattr(submission_crawler.settings, "springer_api_key", "k")
    assert SpringerCrawlerService.search in submission_crawler._active_sources()


@pytest.mark.parametrize(
    ("url", "kind", "host"),
    [
        ("https://www.researchgate.net/profile/X/publication/1/links/a.pdf", "author_uploaded", "ResearchGate"),
        ("https://kangwon.academia.edu/x/paper.pdf", "author_uploaded", "Academia.edu"),
        ("https://arxiv.org/pdf/1706.03762", "preprint", "arXiv"),
        ("https://link.springer.com/content/pdf/10.1007/x.pdf", "other", "link.springer.com"),
    ],
)
def test_full_text_copy_is_labelled_by_host(url: str, kind: str, host: str) -> None:
    copy = crawler_sources.classify_full_text_copy(url)
    assert copy["kind"] == kind
    assert copy["host"] == host


def test_lookalike_host_is_not_treated_as_researchgate() -> None:
    assert crawler_sources.classify_full_text_copy("https://notresearchgate.net/a.pdf")["kind"] == "other"
    assert crawler_sources.classify_full_text_copy(None) is None


def test_scholar_result_labels_researchgate_pdf_and_invents_no_year(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "organic_results": [
            {
                "title": "Packing identification in PE files",
                "link": "https://publisher.example/article/1",
                "publication_info": {"summary": "JW Kim, YS Moon - Journal of Advances, 2026 - publisher.example"},
                "resources": [{"link": "https://www.researchgate.net/publication/1/links/x.pdf"}],
            },
            {"title": "No year given", "publication_info": {"summary": "A Author - Some venue"}},
        ]
    }

    class FakeResponse:
        status_code = 200

        def json(self) -> dict:
            return payload

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None: ...
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args) -> None: ...
        async def get(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(crawler_sources.settings, "serpapi_api_key", "k")
    monkeypatch.setattr(crawler_sources.httpx, "AsyncClient", FakeClient)
    first, second = asyncio.run(GoogleScholarCrawlerService.search("packing", limit=5))

    assert first["year"] == 2026
    assert first["landing_page_url"] == "https://publisher.example/article/1"
    assert first["evidence_json"]["full_text_copy"]["kind"] == "author_uploaded"
    assert second["year"] is None
    assert second["evidence_json"]["full_text_copy"] is None


def test_semantic_scholar_record_maps_doi_and_landing_page() -> None:
    paper = _paper_from_semantic_scholar(
        {
            "paperId": "abc",
            "title": "Attention Is All You Need",
            "authors": [{"name": "Ashish Vaswani"}, {"name": ""}],
            "year": 2017,
            "venue": "NeurIPS",
            "externalIds": {"DOI": "10.5555/3295222.3295349"},
            "url": "https://www.semanticscholar.org/paper/abc",
            "openAccessPdf": None,
        }
    )
    assert paper["source_db"] == "Semantic Scholar"
    assert paper["doi"] == "10.5555/3295222.3295349"
    assert paper["authors"] == ["Ashish Vaswani"]
    assert paper["pdf_url"] is None
    assert paper["landing_page_url"] == "https://www.semanticscholar.org/paper/abc"


def test_landing_page_citation_pdf_url_beats_pdf_anchors() -> None:
    from app.services.references.crawler_sources import PdfLinkParser

    parser = PdfLinkParser("https://journals.example.org/article/1")
    parser.feed(
        '<html><head><meta name="citation_pdf_url" content="/article/file?id=1&type=printable">'
        '</head><body><a href="/supplement.pdf">Supplement</a></body></html>'
    )
    assert parser.citation_pdf_url == "/article/file?id=1&type=printable"
    assert parser.links == ["/supplement.pdf"]


def test_repost_with_a_contradicting_year_is_not_the_cited_work() -> None:
    from app.services.references.submission_crawler import identity_check

    reference = {"publication_year": 2017, "authors_text": "Vaswani, A., Shazeer, N., & Parmar, N. ("}
    repost = {"year": 2025, "authors": ["Ashish Vaswani", "Noam Shazeer"]}
    original = {"year": 2017, "authors": ["Ashish Vaswani"]}
    rebuttal = {"year": 2017, "authors": ["Patrick Mineault"]}
    assert identity_check(reference, repost) == {"year_match": False, "author_match": True}
    assert identity_check(reference, original) == {"year_match": True, "author_match": True}
    assert identity_check(reference, rebuttal)["author_match"] is False
    # Missing metadata is "cannot tell", never a contradiction.
    assert identity_check({"publication_year": None, "authors_text": None}, repost) == {
        "year_match": None,
        "author_match": None,
    }


def test_csl_record_from_doi_registry_maps_year_authors_and_url() -> None:
    from app.services.references.crawler_sources import _paper_from_csl

    paper = _paper_from_csl(
        {
            "title": "Attention Is All You Need",
            "issued": {"date-parts": [[2017]]},
            "author": [{"given": "Ashish", "family": "Vaswani"}, {"literal": "Org"}],
            "URL": "https://arxiv.org/abs/1706.03762",
            "type": "article",
        },
        "10.48550/arxiv.1706.03762",
    )
    assert paper["year"] == 2017
    assert paper["authors"] == ["Ashish Vaswani"]
    assert paper["pdf_url"] == "https://arxiv.org/abs/1706.03762"


def test_cited_doi_must_agree_with_the_citation(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services.references import submission_crawler

    async def fake_resolve(doi: str) -> dict:
        return {
            "status": "resolved",
            "doi": doi,
            "paper": {"title": "A paper about something else", "year": 2017, "authors": ["Ashish Vaswani"]},
        }

    monkeypatch.setattr(submission_crawler.DoiRegistryService, "resolve", fake_resolve)
    reference = {
        "doi": "10.1/x",
        "title": "Attention is all you need",
        "publication_year": 2017,
        "authors_text": "Vaswani, A., & Shazeer, N. (",
    }
    result = asyncio.run(submission_crawler._resolve_cited_doi(reference))
    assert result["agrees"] is False
    assert asyncio.run(submission_crawler._resolve_cited_doi({**reference, "doi": None})) is None
