from app.services.claims.analysis import (
    ExtractedClaim,
    _assess_claim_batch,
    _extract_claims,
    _mark_possible_conflicts,
    _merge_ai_assessment,
)
from app.services.claims.ai_provider import AIAssessment
from types import SimpleNamespace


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


def test_ai_budget_prioritises_the_least_certain_claims() -> None:
    """A model opinion costs a CLI round trip, so unsupported claims go first."""
    from app.services.claims.analysis import ExtractedClaim, _prioritise_for_ai

    def item(support: str, consistency: str, paragraph: int):
        claim = ExtractedClaim(
            text="c", paragraph_index=paragraph, sentence_index=0,
            claim_type="factual", confidence=0.5, consistency=consistency,
        )
        return ("id", claim, {"support_status": support})

    supported_late = item("supported", "consistent", 9)
    supported_conflict = item("supported", "possible_conflict", 5)
    unsupported = item("unsupported", "consistent", 7)

    ordered = _prioritise_for_ai([supported_late, supported_conflict, unsupported])

    assert ordered[0] is unsupported
    assert ordered[1] is supported_conflict
    assert ordered[2] is supported_late
    # Sorting, not filtering: a small thesis still gets every claim assessed.
    assert len(ordered) == 3


def test_headings_are_not_scored_as_claims() -> None:
    """A heading is a label, not an assertion the student is making.

    Markdown markers are stripped long before the claim extractor runs, so a
    title arrives looking like ordinary text. Left in, a supervisor is asked to
    judge the thesis title as an unsupported claim.
    """
    claims = _extract_claims(
        "Supervisor Workload Modelling in Postgraduate Programmes\n\n"
        "Postgraduate supervision load is unevenly distributed across academic staff.\n\n"
    )

    assert [claim.text for claim in claims] == [
        "Postgraduate supervision load is unevenly distributed across academic staff."
    ]


def test_a_cited_sentence_survives_a_missing_full_stop() -> None:
    """The heading rule must not cost a real claim.

    Conversion drops terminal punctuation occasionally, and a claim carrying a
    citation is prose whatever it ends with - dropping it would hide exactly the
    kind of sentence this product exists to check.
    """
    claims = _extract_claims(
        "Supervisory capacity should be modelled as a queueing problem (Alvarez, 2021)\n\n"
    )

    assert len(claims) == 1
    assert claims[0].confidence == 0.9


def test_malformed_claim_batch_retries_smaller_groups(monkeypatch) -> None:
    from app.services.claims import analysis

    batch = [
        (str(index), ExtractedClaim(f"Claim {index} is supported by evidence.", index, index, "factual", 0.9),
         {"evidence_json": {"ingested_paper_excerpts": []}, "verification_status": "verified",
          "verification_confidence": 0.9, "uncertainty_flags": []})
        for index in range(4)
    ]
    sizes = []

    def assess(items, *_args):
        sizes.append(len(items))
        if len(items) == 4:
            raise ValueError("malformed JSON")
        return [SimpleNamespace(item_index=index) for index in range(len(items))]

    monkeypatch.setattr(analysis, "assess_claim_evidence", assess)
    monkeypatch.setattr(analysis, "_merge_ai_assessment", lambda evidence, *_args: evidence.update(ai_checked=True))
    used, error = _assess_claim_batch(batch, SimpleNamespace(provider="test", model="test"), None)

    assert sizes == [4, 2, 2]
    assert used and error is None
    assert all(evidence.get("ai_checked") for _, _, evidence in batch)
