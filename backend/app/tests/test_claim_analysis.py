from app.services.claims.analysis import (
    ExtractedClaim,
    _extract_claims,
    _mark_possible_conflicts,
    _merge_ai_assessment,
)
from app.services.claims.ai_provider import AIAssessment


def test_extract_claims_classifies_quantitative_causal_and_factual_sentences() -> None:
    claims = _extract_claims(
        "The intervention improved accuracy by 25% (Smith, 2021).\n\n"
        "Citation errors lead to unreliable assessment outcomes because metadata is incomplete.\n\n"
        "References\n\nSmith, J. (2021). A source."
    )

    assert [claim.claim_type for claim in claims] == ["quantitative", "causal"]
    assert claims[0].confidence == 0.9
    assert all("A source" not in claim.text for claim in claims)


def test_possible_contradiction_is_flagged_conservatively() -> None:
    claims = [
        ExtractedClaim("Automated verification improves citation metadata accuracy without human review.", 0, 0, "factual", 0.76),
        ExtractedClaim("Automated verification does not improve citation metadata accuracy without human review.", 1, 1, "factual", 0.76),
    ]

    _mark_possible_conflicts(claims)

    assert claims[0].consistency == "possible_conflict"
    assert claims[1].consistency == "possible_conflict"


def test_ai_conflict_never_overrides_deterministic_evidence_silently() -> None:
    evidence = {
        "support_status": "supported",
        "factuality_status": "corroborated",
        "explanation": "Verified reference.",
        "evidence_json": {},
        "uncertainty_flags": [],
    }
    assessment = AIAssessment(
        item_index=0,
        support_status="unsupported",
        confidence=0.91,
        failure_mode="possible_ai_hallucination",
        explanation="Metadata does not establish the quantitative result.",
        requires_human_review=True,
        evidence_ids=[],
    )

    _merge_ai_assessment(evidence, assessment)

    assert evidence["support_status"] == "unverified"
    assert evidence["factuality_status"] == "conflicting"
    assert "ai_deterministic_conflict" in evidence["uncertainty_flags"]
    assert evidence["evidence_json"]["ai_assessment"]["prompt_version"] == "ingested-paper-grounding-v1"
