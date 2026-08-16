"""Unit tests for student feedback generation helpers.

Exercises app.services.feedback.student._feedback_issues and
_revision_suggestions directly (pure functions, no database) to cover the
constructive-guidance behavior for each verification status, and to make
sure feedback language never implies the AI has final academic authority.
"""

from app.services.feedback.student import _feedback_issues, _revision_suggestions, _summary


def _reference(status: str | None, **overrides) -> dict:
    base = {
        "id": "ref-1",
        "raw_text": "Smith, J. (2021). Some paper.",
        "title": "Some paper",
        "verification_status": status,
        "match_explanation": None,
        "uncertainty_flags": [],
    }
    base.update(overrides)
    return base


def test_verified_reference_without_flags_produces_no_issue() -> None:
    issues = _feedback_issues([_reference("verified")])
    assert len(issues) == 1
    assert issues[0]["citation_or_reference"] == "Overall submission"


def test_not_found_reference_produces_specific_issue() -> None:
    issues = _feedback_issues([_reference("not_found")])
    assert len(issues) == 1
    assert "could not be matched in Crossref" in issues[0]["issue"]
    assert issues[0]["reference_id"] == "ref-1"


def test_conflict_reference_produces_specific_issue() -> None:
    issues = _feedback_issues([_reference("conflict")])
    assert "conflicts with matched metadata" in issues[0]["issue"]


def test_lookup_failed_reference_produces_specific_issue() -> None:
    issues = _feedback_issues([_reference("lookup_failed")])
    assert "manual checking" in issues[0]["issue"]


def test_uncertain_reference_produces_specific_issue() -> None:
    issues = _feedback_issues([_reference("uncertain")])
    assert "low" in issues[0]["issue"]


def test_missing_status_reference_produces_generic_manual_verification_issue() -> None:
    issues = _feedback_issues([_reference(None)])
    assert "manual verification" in issues[0]["issue"]


def test_verified_reference_with_flags_still_reported() -> None:
    issues = _feedback_issues([_reference("verified", uncertainty_flags=["publication_year_conflict"])])
    assert len(issues) == 1
    assert issues[0]["reference_id"] == "ref-1"
    assert "publication year conflicts" in issues[0]["issue"]


def test_doi_and_year_conflicts_are_named_for_constructive_correction() -> None:
    issues = _feedback_issues(
        [_reference("conflict", uncertainty_flags=["doi_conflict", "publication_year_conflict"])]
    )
    assert "DOI and publication year conflict" in issues[0]["issue"]
    assert issues[0]["citation_or_reference"] == "Smith, J. (2021). Some paper."


def test_no_issues_falls_back_to_overall_submission_placeholder() -> None:
    issues = _feedback_issues([])
    assert len(issues) == 1
    assert issues[0]["reference_id"] is None
    assert "No unresolved reference issues" in issues[0]["issue"]


def test_revision_required_suggestions_include_resubmission_step() -> None:
    issues = _feedback_issues([_reference("not_found")])
    suggestions = _revision_suggestions("revision_required", issues, "Please fix the bibliography.")
    assert any("Upload a revised thesis version" in suggestion for suggestion in suggestions)
    assert any("Supervisor note: Please fix the bibliography." in suggestion for suggestion in suggestions)


def test_reject_suggestions_point_to_supervisor_discussion() -> None:
    issues = _feedback_issues([_reference("conflict")])
    suggestions = _revision_suggestions("reject", issues, "")
    assert any("Discuss the decision" in suggestion for suggestion in suggestions)


def test_approve_suggestions_recommend_keeping_records() -> None:
    suggestions = _revision_suggestions("approve", [], "")
    assert any("Keep the reviewed version" in suggestion for suggestion in suggestions)


def test_summary_never_claims_final_academic_authority() -> None:
    summary = _summary("My Thesis", "revision_required", "Fix references.")
    assert "do not replace academic judgement" in summary
    assert "revision required" in summary


def test_summary_omits_empty_supervisor_comment_label() -> None:
    summary = _summary("My Thesis", "approved", "")
    assert "Supervisor comment:" not in summary
    assert "Current decision status: approved" in summary
