import asyncio

import pytest

from app.services.references import crawler_sources
from app.services.references.crawler_sources import (
    GoogleScholarCrawlerService,
    IEEECrawlerService,
    ScopusCrawlerService,
    merge_doi_results,
)


@pytest.mark.parametrize(
    ("service", "setting_name"),
    [
        (ScopusCrawlerService, "scopus_api_key"),
        (IEEECrawlerService, "ieee_xplore_api_key"),
        (GoogleScholarCrawlerService, "serpapi_api_key"),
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
