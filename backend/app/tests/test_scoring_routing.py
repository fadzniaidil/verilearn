"""Unit tests for the pure rubric-scoring and risk-routing logic.

These exercise the private helper functions in app.services.scoring.routing
directly (no database, no network) so the highest-risk decision logic in the
product -- rubric scoring and the 0-8/9-14/15-20 risk bands -- has fast,
deterministic coverage.
"""

import pytest

from app.services.scoring import routing
from app.services.learning.policy import evaluate_priority_policy


def test_learning_policy_escalates_priority_without_changing_routing() -> None:
    policy = evaluate_priority_policy(
        "normal", {"sample_count": 3, "adverse_count": 2, "evidence_cutoff": None}
    )
    assert policy.applied_priority == "high"
    assert policy.changed is True
    assert "Routing eligibility was unchanged" in policy.explanation


def test_learning_policy_requires_evidence_and_never_demotes() -> None:
    insufficient = evaluate_priority_policy(
        "normal", {"sample_count": 2, "adverse_count": 2, "evidence_cutoff": None}
    )
    already_high = evaluate_priority_policy(
        "high", {"sample_count": 10, "adverse_count": 0, "evidence_cutoff": None}
    )
    assert insufficient.applied_priority == "normal"
    assert already_high.applied_priority == "high"


def test_learning_policy_never_changes_priority_for_auto_approval() -> None:
    policy = evaluate_priority_policy(
        "normal",
        {"sample_count": 12, "adverse_count": 12, "evidence_cutoff": None},
        eligible_for_human_review=False,
    )

    assert policy.applied_priority == "normal"
    assert policy.changed is False
    assert "not routed for human review" in policy.explanation


# ---------------------------------------------------------------------------
# Existence / credibility / accuracy point tables
# ---------------------------------------------------------------------------


def _reference(status: str | None, plausibility: str | None = None) -> dict:
    return {"verification_status": status, "plausibility_status": plausibility}


def test_existence_points_cover_all_crossref_statuses() -> None:
    assert routing._existence_points(_reference("verified")) == 5.0
    assert routing._existence_points(_reference("uncertain")) == 2.5
    assert routing._existence_points(_reference("lookup_failed")) == 1.5
    assert routing._existence_points(_reference("not_found")) == 0.5
    assert routing._existence_points(_reference("conflict")) == 0.5
    assert routing._existence_points(_reference(None)) == 1.0


def test_unknown_verification_status_scores_conservatively_instead_of_raising() -> None:
    """Regression: an AI plausibility status leaking into the Crossref field used
    to raise KeyError and abort the whole scoring run."""
    for status in ("likely_genuine", "likely_fabricated", "indeterminate", "nonsense"):
        assert routing._existence_points(_reference(status)) == 1.0


def test_fabrication_verdict_collapses_existence_to_zero() -> None:
    assert routing._existence_points(_reference("not_found", "likely_fabricated")) == 0.0
    # Even a Crossref match cannot outvote a fabrication call; it goes to a human.
    assert routing._existence_points(_reference("verified", "likely_fabricated")) == 0.0


def test_genuine_verdict_partially_rehabilitates_an_unindexed_reference() -> None:
    """Unindexed books and regional journals are real, but never score as verified."""
    assert routing._existence_points(_reference("not_found", "likely_genuine")) == 1.5
    assert routing._existence_points(_reference("uncertain", "likely_genuine")) == 3.0
    assert routing._existence_points(_reference("verified", "likely_genuine")) == 5.0


def test_indeterminate_verdict_changes_nothing() -> None:
    for status in ("verified", "uncertain", "not_found", "conflict", None):
        assert routing._existence_points(_reference(status, "indeterminate")) == (
            routing._existence_points(_reference(status))
        )


def test_credibility_points_reward_doi_and_venue_matches() -> None:
    verified_full = {"verification_status": "verified", "matched_doi": "10.1/x", "matched_venue": "Journal"}
    verified_bare = {"verification_status": "verified", "matched_doi": None, "matched_venue": None}
    assert routing._credibility_points(verified_full) == 5.0
    assert routing._credibility_points(verified_bare) == 4.0

    uncertain_with_venue = {"verification_status": "uncertain", "matched_venue": "Journal"}
    uncertain_without_venue = {"verification_status": "uncertain", "matched_venue": None}
    assert routing._credibility_points(uncertain_with_venue) == 2.5
    assert routing._credibility_points(uncertain_without_venue) == 2.0

    assert routing._credibility_points({"verification_status": "lookup_failed"}) == 1.5
    assert routing._credibility_points({"verification_status": None}) == 1.0
    assert routing._credibility_points({"verification_status": "not_found"}) == 0.5


def test_accuracy_points_penalize_conflicts() -> None:
    assert routing._accuracy_points({"verification_status": "verified", "verification_flags": []}) == 5.0
    assert routing._accuracy_points({"verification_status": "uncertain", "verification_flags": []}) == 2.5
    assert routing._accuracy_points({"verification_status": "lookup_failed", "verification_flags": []}) == 1.5
    assert routing._accuracy_points({"verification_status": None, "verification_flags": []}) == 1.0
    assert routing._accuracy_points(
        {"verification_status": "conflict", "verification_flags": ["doi_conflict"]}
    ) == 0.0
    assert routing._accuracy_points(
        {"verification_status": "conflict", "verification_flags": ["publication_year_conflict"]}
    ) == 0.0
    assert routing._accuracy_points({"verification_status": "not_found", "verification_flags": []}) == 0.5


def test_round_criterion_handles_empty_and_averages() -> None:
    assert routing._round_criterion([]) == 0
    assert routing._round_criterion([5.0, 5.0]) == 5
    assert routing._round_criterion([1.0, 2.0]) == round((1.0 + 2.0) / 2)


# ---------------------------------------------------------------------------
# Relevance scoring (citation/reference coverage proxy)
# ---------------------------------------------------------------------------


def test_relevance_score_zero_counts_returns_minimum() -> None:
    flags: list[str] = []
    assert routing._relevance_score({"citation_count": 0}, [], flags) == 1
    assert "limited_relevance_analysis" in flags


def test_relevance_score_scales_with_coverage() -> None:
    references = [{}] * 10
    high_coverage = routing._relevance_score({"citation_count": 9}, references, [])
    mid_coverage = routing._relevance_score({"citation_count": 6}, references, [])
    low_coverage = routing._relevance_score({"citation_count": 2}, references, [])
    assert high_coverage == 3
    assert mid_coverage == 2
    assert low_coverage == 1


# ---------------------------------------------------------------------------
# Overall confidence
# ---------------------------------------------------------------------------


def test_overall_confidence_is_low_with_no_verification_confidences() -> None:
    confidence = routing._overall_confidence({"status": "parsed"}, [], [], [])
    assert confidence == 0.2


def test_overall_confidence_penalizes_unparsed_documents_and_limited_relevance() -> None:
    references = [{"verification_status": "verified"}]
    base = routing._overall_confidence({"status": "parsed"}, references, [0.9], [])
    penalized_parse = routing._overall_confidence({"status": "failed"}, references, [0.9], [])
    penalized_relevance = routing._overall_confidence(
        {"status": "parsed"}, references, [0.9], ["limited_relevance_analysis"]
    )
    assert penalized_parse < base
    assert penalized_relevance < base
    assert 0.0 <= base <= 0.99


def test_overall_confidence_never_exceeds_bounds() -> None:
    references = [{"verification_status": "verified"}] * 3
    confidence = routing._overall_confidence({"status": "parsed"}, references, [1.5, 1.5, 1.5], [])
    assert 0.0 <= confidence <= 0.99


# ---------------------------------------------------------------------------
# Risk classification / routing bands (0-8 high, 9-14 medium, 15-20 low)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("score", [0, 4, 8])
def test_classify_risk_high_band_is_prioritized_for_review(score: int) -> None:
    result = routing._classify_risk(score, confidence=0.95, uncertainty_flags=[])
    assert result["risk_level"] == "high"
    assert result["priority"] == "high"
    assert result["routing_decision"] == "human_review_required"


@pytest.mark.parametrize("score", [9, 11, 14])
def test_classify_risk_medium_band_always_routes_to_review(score: int) -> None:
    result = routing._classify_risk(score, confidence=0.99, uncertainty_flags=[])
    assert result["risk_level"] == "medium"
    assert result["priority"] == "normal"
    assert result["routing_decision"] == "human_review_required"


@pytest.mark.parametrize("score", [15, 18, 20])
def test_classify_risk_low_band_with_high_confidence_auto_approves(score: int) -> None:
    result = routing._classify_risk(score, confidence=0.9, uncertainty_flags=[])
    assert result["risk_level"] == "low"
    assert result["routing_decision"] == "auto_approved"


def test_classify_risk_low_band_with_low_confidence_routes_to_review() -> None:
    result = routing._classify_risk(18, confidence=0.5, uncertainty_flags=[])
    assert result["risk_level"] == "low"
    assert result["routing_decision"] == "human_review_required"


def test_classify_risk_low_band_at_confidence_threshold_boundary() -> None:
    just_below = routing._classify_risk(18, confidence=routing.HIGH_CONFIDENCE_THRESHOLD - 0.001, uncertainty_flags=[])
    at_threshold = routing._classify_risk(18, confidence=routing.HIGH_CONFIDENCE_THRESHOLD, uncertainty_flags=[])
    assert just_below["routing_decision"] == "human_review_required"
    assert at_threshold["routing_decision"] == "auto_approved"


def test_classify_risk_low_band_with_review_worthy_flag_forces_review() -> None:
    result = routing._classify_risk(20, confidence=0.99, uncertainty_flags=["crossref_not_found"])
    assert result["risk_level"] == "low"
    assert result["routing_decision"] == "human_review_required"
    assert "uncertain or conflicting signals" in result["explanation"]


@pytest.mark.parametrize("flag", ["doi_conflict", "publication_year_conflict"])
def test_classify_risk_low_band_with_conflict_forces_review(flag: str) -> None:
    result = routing._classify_risk(20, confidence=0.99, uncertainty_flags=[flag])
    assert result == {
        "risk_level": "low",
        "priority": "normal",
        "routing_decision": "human_review_required",
        # Recorded so a routing decision stays reconstructable after the
        # configured threshold changes.
        "high_confidence_threshold": routing.settings.high_confidence_threshold,
        "explanation": (
            "Low-risk score has uncertain or conflicting signals that require supervisor review."
        ),
    }


def test_classify_risk_low_band_ignores_benign_limited_relevance_flag() -> None:
    result = routing._classify_risk(20, confidence=0.99, uncertainty_flags=["limited_relevance_analysis"])
    assert result["risk_level"] == "low"
    assert result["routing_decision"] == "auto_approved"


def test_review_worthy_flags_excludes_only_the_benign_flag() -> None:
    assert routing._review_worthy_flags(["limited_relevance_analysis"]) == set()
    assert routing._review_worthy_flags(["limited_relevance_analysis", "doi_conflict"]) == {"doi_conflict"}
    assert routing._review_worthy_flags([]) == set()


def test_calculate_rubric_flags_unverified_references() -> None:
    parsed_document = {"citation_count": 2, "status": "parsed", "uncertainty_flags": []}
    references = [
        {
            "verification_status": None,
            "verification_confidence": None,
            "matched_doi": None,
            "matched_venue": None,
            "verification_flags": None,
        }
    ]
    result = routing._calculate_rubric(parsed_document, references)
    assert "unverified_references_present" in result["uncertainty_flags"]
    assert "limited_relevance_analysis" in result["uncertainty_flags"]
    assert result["total_score"] == (
        result["existence_score"] + result["credibility_score"] + result["relevance_score"] + result["accuracy_score"]
    )


def test_calculate_rubric_uses_claim_evidence_for_relevance_and_review() -> None:
    parsed_document = {"citation_count": 2, "status": "parsed", "uncertainty_flags": []}
    references = [
        {
            "verification_status": "verified",
            "verification_confidence": 0.95,
            "matched_doi": "10.1/example",
            "matched_venue": "Journal",
            "verification_flags": [],
        }
    ]
    claim_summary = {
        "claim_count": 4,
        "supported_count": 3,
        "review_required_count": 1,
        "uncertainty_flags": ["claims_require_human_review"],
    }

    result = routing._calculate_rubric(parsed_document, references, claim_summary)

    assert result["relevance_score"] == 4
    assert "claim_evidence_review_required" in result["uncertainty_flags"]
    assert "claim-to-citation" in result["explanation"]["relevance"]


# ---------------------------------------------------------------------------
# Error signalling
# ---------------------------------------------------------------------------


def test_parsed_but_empty_references_is_not_reported_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A parsed submission with zero references must not look like a 404.

    The submission exists and has been analyzed, so the caller needs to be told to
    check parsing output -- not that the submission is missing. Regression test for
    the case where both conditions raised the same KeyError.
    """
    monkeypatch.setattr(
        routing,
        "_current_parsed_document",
        lambda connection, submission_id: {"id": "parsed-1", "thesis_version_id": "tv-1"},
    )
    monkeypatch.setattr(routing, "_references_with_latest_verifications", lambda connection, parsed_id: [])

    with pytest.raises(routing.NoReferencesToScoreError) as excinfo:
        routing.score_and_route_submission(None, "submission-1")

    assert excinfo.value.submission_id == "submission-1"
    assert not isinstance(excinfo.value, KeyError)


# ---------------------------------------------------------------------------
# Threshold configurability and provenance
# ---------------------------------------------------------------------------


def test_confidence_threshold_is_read_at_call_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """A setting that only takes effect after a restart is a setting in name only.

    Both plan documents list the confidence threshold as an open decision, so it
    has to be changeable without a code deploy - and the change has to apply to
    the next decision, not the next restart.
    """
    flags: list[str] = []
    monkeypatch.setattr(routing.settings, "high_confidence_threshold", 0.95)
    strict = routing._classify_risk(total_score=18, confidence=0.9, uncertainty_flags=flags)
    assert strict["routing_decision"] == "human_review_required"

    monkeypatch.setattr(routing.settings, "high_confidence_threshold", 0.50)
    lenient = routing._classify_risk(total_score=18, confidence=0.9, uncertainty_flags=flags)
    assert lenient["routing_decision"] == "auto_approved"


def test_the_threshold_that_decided_is_recorded_on_the_result() -> None:
    """A row saying 'auto_approved' without saying what confidence was required
    cannot be audited once the constant moves."""
    result = routing._classify_risk(
        total_score=18,
        confidence=0.99,
        uncertainty_flags=[],
        high_confidence_threshold=0.7,
    )
    assert result["routing_decision"] == "auto_approved"
    assert result["high_confidence_threshold"] == 0.7


def test_raising_the_threshold_cannot_widen_auto_approval_for_flagged_cases() -> None:
    """Configurability must not become a way around the human-review rule.

    A review-worthy flag routes to a person whatever the threshold says - the
    learning loop and the settings are both forbidden from widening autonomous
    approval for uncertain cases.
    """
    result = routing._classify_risk(
        total_score=20,
        confidence=1.0,
        uncertainty_flags=["crossref_not_found"],
        high_confidence_threshold=0.0,
    )
    assert result["routing_decision"] == "human_review_required"
