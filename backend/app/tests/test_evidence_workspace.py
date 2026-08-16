from app.services.supervisors.evidence_workspace import _claim_from_row


def _row(**overrides):
    row = {
        "id": "claim-1",
        "claim_text": "The reported result is supported by the cited study.",
        "paragraph_index": 2,
        "claim_type": "factual",
        "extraction_confidence": 0.9,
        "logical_consistency_status": "consistent",
        "argument_strength": 0.9,
        "claim_uncertainty_flags": [],
        "support_status": "supported",
        "factuality_status": "corroborated",
        "alignment_score": 0.95,
        "explanation": "The citation and verified reference are aligned.",
        "citation_id": "citation-1",
        "citation_text": "(Example, 2025)",
        "reference_id": "reference-1",
        "evidence_uncertainty_flags": [],
    }
    row.update(overrides)
    return row


def test_supported_corroborated_claim_does_not_require_review() -> None:
    claim = _claim_from_row(_row())

    assert claim.requires_human_review is False
    assert claim.uncertainty_flags == []


def test_uncertain_or_conflicting_claim_requires_review_and_preserves_flags() -> None:
    claim = _claim_from_row(
        _row(
            support_status="unverified",
            factuality_status="conflicting",
            claim_uncertainty_flags=["possible_logical_conflict"],
            evidence_uncertainty_flags=["ai_deterministic_conflict", "possible_logical_conflict"],
        )
    )

    assert claim.requires_human_review is True
    assert claim.uncertainty_flags == [
        "possible_logical_conflict",
        "ai_deterministic_conflict",
    ]

