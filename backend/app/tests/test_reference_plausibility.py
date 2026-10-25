"""Tests for the AI fabrication check on references Crossref could not confirm.

The behaviour that matters most is the one that is easiest to get wrong: a real
but unindexed source must NOT be called fabricated just because Crossref has no
record of it. These exercise the provider client and the result mapping directly,
with no network access.
"""

import json
import subprocess

import pytest

from app.services import ai_cli
from app.services.ai_settings import RuntimeAIConfig
from app.services.references import ai_plausibility
from app.services.references.ai_plausibility import PlausibilityAssessment
from app.services.references.verification import _plausibility_result, _unavailable_result

CONFIG = RuntimeAIConfig("claude_cli", "claude-sonnet-5", True)


def _assessment(**overrides) -> PlausibilityAssessment:
    base = dict(
        item_index=0,
        assessment="indeterminate",
        confidence=0.4,
        signals=[],
        explanation="Not indexed by Crossref; metadata is internally coherent.",
        requires_human_review=False,
        evidence_ids=[],
    )
    base.update(overrides)
    return PlausibilityAssessment(**base)


def _fake_cli(captured: dict, result: str):
    """Stand in for the Claude CLI subprocess, capturing what it was sent."""

    def _run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        envelope = json.dumps({"is_error": False, "subtype": "success", "result": result})
        return subprocess.CompletedProcess(command, 0, stdout=envelope, stderr="")

    return _run


def _assessments(*assessments: dict) -> str:
    return json.dumps({"assessments": list(assessments)})


def test_claude_call_sends_only_reference_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli(
            captured,
            _assessments(
                {
                    "item_index": 0,
                    "assessment": "likely_fabricated",
                    "confidence": 0.82,
                    "signals": ["doi_prefix_does_not_belong_to_named_publisher"],
                    "explanation": "The DOI prefix belongs to a different publisher.",
                    "requires_human_review": True,
                    "evidence_ids": [],
                }
            ),
        ),
    )

    results = ai_plausibility.assess_reference_plausibility(
        [
            {
                "item_index": 0,
                "reference_text": "Nguyen, T. (2023). Invented title. Fake Journal, 9(2), 1-10.",
                "parsed_doi": "10.9999/not-real",
                "crossref_status": "not_found",
            }
        ],
        CONFIG,
    )

    assert results[0].assessment == "likely_fabricated"
    assert results[0].requires_human_review is True

    # The privacy boundary: the data payload carries reference metadata only.
    # Scoped to the user message on purpose — the system prompt legitimately
    # mentions students when explaining the task.
    sent_items = json.loads(captured["kwargs"]["input"])["items"]
    assert set(sent_items[0]) <= {
        "item_index",
        "reference_text",
        "parsed_title",
        "parsed_authors",
        "parsed_year",
        "parsed_doi",
        "crossref_status",
        "crossref_confidence",
        "crossref_explanation",
        "crossref_match_features",
        "ingested_paper_excerpts",
    }


def test_disabled_provider_returns_no_assessments() -> None:
    assert ai_plausibility.assess_reference_plausibility(
        [{"item_index": 0}], RuntimeAIConfig("claude_cli", "claude-sonnet-5", False)
    ) == []
    assert ai_plausibility.assess_reference_plausibility([], CONFIG) == []


def test_incomplete_batch_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A model that skips an item must fail loudly, not leave a reference unassessed."""
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli(
            {},
            _assessments(
                {
                    "item_index": 0,
                    "assessment": "likely_genuine",
                    "confidence": 0.7,
                    "signals": [],
                    "explanation": "Coherent metadata for a real book.",
                    "requires_human_review": False,
                    "evidence_ids": [],
                }
            ),
        ),
    )

    with pytest.raises(ValueError, match="incomplete or duplicate"):
        ai_plausibility.assess_reference_plausibility(
            [{"item_index": 0}, {"item_index": 1}], CONFIG
        )


def test_unindexed_but_genuine_reference_is_not_flagged() -> None:
    """The false-positive guard: `likely_genuine` must not route or accuse."""
    result = _plausibility_result(_assessment(assessment="likely_genuine", confidence=0.78), [], CONFIG)

    assert result.status == "likely_genuine"
    assert result.source == "ai_plausibility"
    assert "possible_ai_hallucination" not in result.uncertainty_flags
    assert "requires_human_review" not in result.uncertainty_flags


def test_fabrication_always_reaches_a_human_even_at_low_confidence() -> None:
    result = _plausibility_result(
        _assessment(
            assessment="likely_fabricated",
            confidence=0.31,
            signals=["title_welds_two_unrelated_works"],
            requires_human_review=False,  # the model's own opinion does not get the last word
        ),
        [],
        CONFIG,
    )

    assert result.status == "likely_fabricated"
    assert "possible_ai_hallucination" in result.uncertainty_flags
    assert "requires_human_review" in result.uncertainty_flags
    assert "ai_signal:title_welds_two_unrelated_works" in result.uncertainty_flags


def test_indeterminate_assessment_records_the_grounding_it_used() -> None:
    excerpts = [
        {
            "evidence_id": "version-1:4",
            "paper_id": "paper-1",
            "paper_title": "A related ingested paper",
            "excerpt": "…",
        }
    ]
    result = _plausibility_result(_assessment(evidence_ids=["version-1:4"]), excerpts, CONFIG)

    assert result.status == "indeterminate"
    assert result.evidence_json["ingested_paper_excerpts"] == excerpts
    assert result.evidence_json["cited_evidence_ids"] == ["version-1:4"]
    assert result.evidence_json["provider"] == "claude_cli"
    assert "no_ingested_paper_evidence" not in result.uncertainty_flags


def test_missing_second_brain_evidence_is_recorded_not_hidden() -> None:
    result = _plausibility_result(_assessment(), [], CONFIG)
    assert "no_ingested_paper_evidence" in result.uncertainty_flags


def test_provider_failure_degrades_to_indeterminate_and_human_review() -> None:
    """A check that could not run must stay visible, never silently vanish."""
    result = _unavailable_result([], "ReadTimeout", CONFIG)

    assert result.status == "indeterminate"
    assert result.confidence == 0.0
    assert result.uncertainty_flags == ["ai_plausibility_unavailable", "requires_human_review"]
    assert result.evidence_json["error_type"] == "ReadTimeout"
    assert "supervisor should review" in result.explanation


def test_item_builder_emits_reference_metadata_only() -> None:
    """Enforced at the source, so the payload cannot grow thesis text by accident."""
    from app.services.references.verification import _build_plausibility_item

    item = _build_plausibility_item(
        0,
        {
            "id": "ref-1",
            "raw_text": "Nguyen, T. (2023). A title. Journal, 9(2), 1-10.",
            "title": "A title",
            "authors_text": "Nguyen, T.",
            "publication_year": 2023,
            "doi": None,
            "crossref_status": "not_found",
            "crossref_confidence": 0.0,
            "crossref_explanation": "No Crossref work matched this reference.",
            "crossref_evidence": {"match_features": {"title_similarity": 0.0}},
        },
        [],
    )

    assert set(item) == {
        "item_index",
        "reference_text",
        "parsed_title",
        "parsed_authors",
        "parsed_year",
        "parsed_doi",
        "crossref_status",
        "crossref_confidence",
        "crossref_explanation",
        "crossref_match_features",
        "ingested_paper_excerpts",
    }
    # The reference's own database id is not needed by the model and does not travel.
    assert "ref-1" not in json.dumps(item)
