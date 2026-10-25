"""Tests for the claim-evidence assessment provider.

The provider runs through the local Claude Code CLI. What is worth pinning down
is the contract the caller depends on: a disabled provider yields nothing rather
than failing, only bounded claim and reference metadata is transmitted, and any
malformed or incomplete response is rejected instead of being trusted.
"""

import json
import subprocess

import pytest

from app.services import ai_cli
from app.services.ai_settings import RuntimeAIConfig
from app.services.claims import ai_provider

CONFIG = RuntimeAIConfig("claude_cli", "claude-sonnet-5", True)

ITEM = {
    "item_index": 0,
    "claim": "Accuracy improved by 20%.",
    "citation": "(Smith, 2024)",
    "reference": "Smith (2024). Study.",
    "verification_status": "verified",
    "verification_confidence": 0.9,
}


def _fake_cli(captured: dict, result: str, is_error: bool = False):
    def _run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        envelope = json.dumps({"is_error": is_error, "subtype": "success", "result": result})
        return subprocess.CompletedProcess(command, 0, stdout=envelope, stderr="")

    return _run


def _assessment(**overrides) -> dict:
    base = {
        "item_index": 0,
        "support_status": "unverified",
        "confidence": 0.65,
        "failure_mode": "uncertain",
        "explanation": "No ingested excerpt addressed this claim.",
        "requires_human_review": True,
        "evidence_ids": [],
    }
    base.update(overrides)
    return base


def test_assessment_round_trips_through_the_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli(captured, json.dumps({"assessments": [_assessment()]})),
    )

    results = ai_provider.assess_claim_evidence([ITEM], CONFIG)

    assert results[0].support_status == "unverified"
    assert results[0].requires_human_review is True
    assert "--model" in captured["command"]
    assert "claude-sonnet-5" in captured["command"]


def test_only_bounded_claim_and_reference_metadata_is_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict = {}
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli(captured, json.dumps({"assessments": [_assessment()]})),
    )

    ai_provider.assess_claim_evidence([ITEM], CONFIG)

    sent = json.loads(captured["kwargs"]["input"])
    assert sent["items"] == [ITEM]
    # No full thesis text, and nothing identifying the student.
    assert set(sent) == {"prompt_version", "items"}


def test_provider_is_disabled_without_explicit_enablement() -> None:
    assert ai_provider.assess_claim_evidence(
        [ITEM], RuntimeAIConfig("claude_cli", "claude-sonnet-5", False)
    ) == []
    assert ai_provider.assess_claim_evidence([], CONFIG) == []


def test_hallucination_failure_mode_survives_the_round_trip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli(
            {},
            json.dumps(
                {
                    "assessments": [
                        _assessment(
                            support_status="unsupported",
                            failure_mode="possible_ai_hallucination",
                            confidence=0.88,
                        )
                    ]
                }
            ),
        ),
    )

    result = ai_provider.assess_claim_evidence([ITEM], CONFIG)[0]

    assert result.failure_mode == "possible_ai_hallucination"
    assert result.support_status == "unsupported"


def test_incomplete_batch_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A skipped item must fail loudly, not leave a claim silently unassessed."""
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli({}, json.dumps({"assessments": [_assessment()]})),
    )

    with pytest.raises(ValueError, match="incomplete or duplicate"):
        ai_provider.assess_claim_evidence([ITEM, {**ITEM, "item_index": 1}], CONFIG)


def test_malformed_output_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_cli({}, json.dumps({"assessments": [{"item_index": 0}]})),
    )

    with pytest.raises(ValueError, match="invalid structured output"):
        ai_provider.assess_claim_evidence([ITEM], CONFIG)
