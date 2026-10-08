"""Tests for the local Claude CLI provider.

The behaviours worth pinning down are the safety ones: untrusted student text
must never reach a shell, tools must be off, and every failure mode must raise
rather than return something a caller could mistake for a clean assessment.
"""

import json
import subprocess

import pytest

from app.services import ai_cli
from app.services.ai_settings import RuntimeAIConfig
from app.services.references import ai_plausibility

CLI_CONFIG = RuntimeAIConfig("claude_cli", "claude-sonnet-5", True)


def _fake_run(captured: dict, *, stdout: str = "", returncode: int = 0, raises=None):
    def _run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        if raises is not None:
            raise raises
        return subprocess.CompletedProcess(command, returncode, stdout=stdout, stderr="")

    return _run


def _envelope(result: str, is_error: bool = False) -> str:
    return json.dumps({"is_error": is_error, "subtype": "success", "result": result})


def test_untrusted_text_goes_on_stdin_and_never_through_a_shell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict = {}
    monkeypatch.setattr(
        ai_cli.subprocess, "run", _fake_run(captured, stdout=_envelope('{"ok": true}'))
    )

    hostile = 'Smith, J. (2020). "; rm -rf / #. Journal, 1(1).'
    ai_cli.run_structured_prompt("system", {"items": [{"reference_text": hostile}]})

    assert captured["kwargs"]["shell"] is False
    assert isinstance(captured["command"], list)
    # The dangerous string is data on stdin, never a command argument. It arrives
    # JSON-encoded, so compare after decoding rather than by substring.
    sent = json.loads(captured["kwargs"]["input"])
    assert sent["items"][0]["reference_text"] == hostile
    assert not any(hostile in part for part in captured["command"])
    assert captured["kwargs"]["timeout"] > 0


def test_tools_are_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    """An agentic CLI reading untrusted bibliographies must not be able to act."""
    captured: dict = {}
    monkeypatch.setattr(
        ai_cli.subprocess, "run", _fake_run(captured, stdout=_envelope('{"ok": true}'))
    )

    ai_cli.run_structured_prompt("system", {"ping": True})

    command = captured["command"]
    assert "--disallowed-tools" in command
    for tool in ("Bash", "Write", "WebFetch"):
        assert tool in command
    assert "--print" in command and "json" in command


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"raises": FileNotFoundError()}, "was not found"),
        ({"raises": subprocess.TimeoutExpired("claude", 1)}, "timed out"),
        ({"returncode": 1}, "exited with status"),
        ({"stdout": "not json at all"}, "unparsable"),
        ({"stdout": json.dumps({"is_error": True})}, "reported an error"),
        ({"stdout": json.dumps({"is_error": False, "result": "   "})}, "no result text"),
    ],
)
def test_every_failure_mode_raises(
    monkeypatch: pytest.MonkeyPatch, kwargs: dict, match: str
) -> None:
    monkeypatch.setattr(ai_cli.subprocess, "run", _fake_run({}, **kwargs))
    with pytest.raises(ai_cli.ClaudeCLIError, match=match):
        ai_cli.run_structured_prompt("system", {"ping": True})


def test_code_fence_is_stripped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_run({}, stdout=_envelope('```json\n{"assessments": []}\n```')),
    )
    assert ai_cli.run_structured_prompt("system", {}) == '{"assessments": []}'


def test_provider_is_ready_without_any_credential() -> None:
    """The whole point: no key exists anywhere, and readiness is purely `enabled`."""
    assert CLI_CONFIG.is_ready is True
    assert RuntimeAIConfig("claude_cli", "claude-sonnet-5", False).is_ready is False
    assert not hasattr(CLI_CONFIG, "api_key")


def test_plausibility_runs_through_the_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_run(
            captured,
            stdout=_envelope(
                json.dumps(
                    {
                        "assessments": [
                            {
                                "item_index": 0,
                                "assessment": "likely_fabricated",
                                "confidence": 0.77,
                                "signals": ["doi_prefix_mismatch"],
                                "explanation": "The DOI prefix belongs to another publisher.",
                                "requires_human_review": True,
                                "evidence_ids": [],
                            }
                        ]
                    }
                )
            ),
        ),
    )

    results = ai_plausibility.assess_reference_plausibility(
        [{"item_index": 0, "reference_text": "Nguyen, T. (2023)."}], CLI_CONFIG
    )

    assert results[0].assessment == "likely_fabricated"
    assert "--model" in captured["command"]


def test_cli_malformed_assessment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_cli.subprocess,
        "run",
        _fake_run({}, stdout=_envelope('{"assessments": [{"item_index": 0}]}')),
    )
    with pytest.raises(ValueError, match="invalid structured output"):
        ai_plausibility.assess_reference_plausibility([{"item_index": 0}], CLI_CONFIG)
