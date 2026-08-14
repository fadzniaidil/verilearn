"""Unit tests for reference-verification status classification.

Exercises app.services.references.verification._assess_crossref_match
directly with fabricated CrossrefLookup/CrossrefWork values, so the
missing / uncertain / conflicting / failed lookup states -- which must
never resolve to a false "verified" -- are covered without any network
access.
"""

from app.services.references.crossref import CrossrefLookup, CrossrefWork
from app.services.references.verification import _assess_crossref_match


def _reference(**overrides) -> dict:
    base = {
        "id": "ref-1",
        "doi": "10.1234/example.2021.55",
        "title": "Detecting hallucinated academic references",
        "authors_text": "Smith, J.",
        "publication_year": 2021,
    }
    base.update(overrides)
    return base


def _lookup(*, work: CrossrefWork | None, error_message: str | None = None) -> CrossrefLookup:
    return CrossrefLookup(
        lookup_key="doi:10.1234/example.2021.55",
        lookup_type="doi",
        request_url="https://api.crossref.org/works/10.1234/example.2021.55",
        status_code=200 if error_message is None else None,
        response_json={},
        error_message=error_message,
        work=work,
    )


def _work(**overrides) -> CrossrefWork:
    base = dict(
        doi="10.1234/example.2021.55",
        title="Detecting hallucinated academic references",
        authors_text="Smith, J.",
        publication_year=2021,
        venue="Journal of Academic Integrity",
        raw={},
    )
    base.update(overrides)
    return CrossrefWork(**base)


def test_matching_doi_title_author_year_is_verified() -> None:
    reference = _reference()
    lookup = _lookup(work=_work())

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "verified"
    assert result.confidence >= 0.82
    assert result.uncertainty_flags == []
    assert result.evidence_json["match_features"]["doi_match"] is True


def test_missing_crossref_work_is_not_found() -> None:
    reference = _reference()
    lookup = _lookup(work=None)

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "not_found"
    assert result.confidence == 0.0
    assert "crossref_not_found" in result.uncertainty_flags


def test_network_or_api_error_is_lookup_failed_not_verified() -> None:
    reference = _reference()
    lookup = _lookup(work=None, error_message="ConnectError: connection refused")

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "lookup_failed"
    assert result.confidence == 0.0
    assert "crossref_lookup_failed" in result.uncertainty_flags


def test_doi_conflict_is_flagged_as_conflict_not_verified() -> None:
    reference = _reference(doi="10.9999/wrong-doi")
    lookup = _lookup(work=_work(doi="10.1234/example.2021.55"))

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "conflict"
    assert "doi_conflict" in result.uncertainty_flags


def test_publication_year_conflict_is_flagged_as_conflict() -> None:
    reference = _reference(doi=None, publication_year=2021)
    lookup = _lookup(work=_work(doi=None, publication_year=2019))

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "conflict"
    assert "publication_year_conflict" in result.uncertainty_flags


def test_weak_title_match_without_doi_is_uncertain_not_verified() -> None:
    reference = _reference(
        doi=None,
        title="A completely different paper about unrelated topics",
        authors_text="Nobody, N.",
        publication_year=None,
    )
    lookup = _lookup(work=_work(doi=None, publication_year=None))

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "uncertain"
    assert result.confidence < 0.82


def test_moderate_confidence_without_doi_is_uncertain_not_verified() -> None:
    reference = _reference(
        doi=None,
        title="Detecting hallucinated academic references in FYP drafts",
        authors_text="Smith, J.",
        publication_year=2021,
    )
    lookup = _lookup(work=_work(doi=None))

    result = _assess_crossref_match(reference, lookup)

    assert result.status == "uncertain"
    assert result.confidence < 0.82
    assert "low_match_confidence" in result.uncertainty_flags or "weak_crossref_match" in result.uncertainty_flags


def test_confidence_is_clamped_between_zero_and_point_ninety_nine() -> None:
    reference = _reference()
    lookup = _lookup(work=_work())

    result = _assess_crossref_match(reference, lookup)

    assert 0.0 <= result.confidence <= 0.99
