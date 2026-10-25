import asyncio

from app.services.references import venue_check
from app.services.references.venue_check import classify_issue, parse_journal_citation

CITATION = (
    "Alvarez, M., & Whitfield, T. (2021). Queueing models of academic supervision. "
    "Journal of Higher Education Policy and Management, 43(2), 211-228."
)


def _article(title: str, page: str, issue: str = "2", volume: str = "43") -> dict:
    return {"title": title, "page": page, "issue": issue, "volume": volume, "doi": None}


def test_parses_apa_journal_tail() -> None:
    parsed = parse_journal_citation(CITATION)
    assert parsed == {
        "journal": "Journal of Higher Education Policy and Management",
        "volume": "43",
        "issue": "2",
        "first_page": 211,
        "last_page": 228,
    }


def test_non_journal_reference_is_not_checkable() -> None:
    assert parse_journal_citation("Smith, J. (2019). A book about things. Penguin.") is None
    assert parse_journal_citation(None) is None


def test_matching_title_in_issue_is_found() -> None:
    result = classify_issue(
        parse_journal_citation(CITATION),
        "Queueing models of academic supervision",
        [_article("Queueing models of academic supervision", "211-228")],
    )
    assert result["status"] == "found_in_issue"


def test_other_article_on_cited_pages_is_reported() -> None:
    result = classify_issue(
        parse_journal_citation(CITATION),
        "Queueing models of academic supervision",
        [_article("Doctoral employment in the UK", "205-220"), _article("Other", "300-310")],
    )
    assert result["status"] == "pages_occupied"
    assert [a["title"] for a in result["occupying_articles"]] == ["Doctoral employment in the UK"]


def test_indexed_issue_without_title_or_overlap_is_not_in_issue() -> None:
    result = classify_issue(
        parse_journal_citation(CITATION),
        "Queueing models of academic supervision",
        [_article("Something else", "131-150"), _article("Other issue", "211-228", issue="3")],
    )
    assert result["status"] == "not_in_issue"
    assert result["issue_article_count"] == 1


def test_front_matter_only_issue_is_inconclusive_not_absence() -> None:
    # The real JHEPM 43(2) case: Crossref lists only the editors' letter.
    result = classify_issue(
        parse_journal_citation(CITATION),
        "Queueing models of academic supervision",
        [_article("Letter from the editors", "131-131")],
    )
    assert result["status"] == "issue_not_indexed"


def test_lookup_failure_is_recorded_not_raised(monkeypatch) -> None:
    async def boom(*_args, **_kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr(venue_check, "_find_journal", boom)
    result = asyncio.run(venue_check.check_venue(CITATION, "Queueing models", 2021))
    assert result["status"] == "lookup_failed"
