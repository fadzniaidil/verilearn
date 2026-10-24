"""The response cache, and THE_COUNCIL as escalation.

Two features that pull in opposite directions, so the tests pin where each one
stops:

- the cache must return a stored answer for identical input and must *not*
  return one when anything that could change the answer has changed;
- a failure must never be cached, because "this could not be checked" served as
  an answer is the exact confusion this product exists to prevent;
- the council must run only for cases a single model could not settle, must
  never fail the run that called it, and must keep every member's response
  rather than just the synthesis.
"""

import json
import os
from pathlib import Path

import pytest

from app.core.config import settings
from app.db.connection import get_connection
from app.db.migrate import run_migrations
from app.services import ai_cache, council
from app.services.ai_settings import AIProviderError, RuntimeAIConfig, run_provider_prompt

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")

CONFIG = RuntimeAIConfig("claude_cli", "claude-sonnet-5", True)


@pytest.fixture()
def connection():
    settings.database_url = TEST_DATABASE_URL
    # These tests talk to the database directly rather than through the app, so
    # nothing else here would have applied the migrations that create the tables
    # under test.
    run_migrations()
    for conn in get_connection():
        conn.execute("DELETE FROM ai_response_cache")
        conn.execute("DELETE FROM council_deliberations")
        yield conn
        conn.execute("DELETE FROM ai_response_cache")
        conn.execute("DELETE FROM council_deliberations")
        break


# ---------------------------------------------------------------------------
# The cache
# ---------------------------------------------------------------------------


def test_an_identical_request_does_not_reach_the_model(
    connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The whole point: a re-check of unchanged text costs nothing."""
    calls: list[int] = []

    def _once(*_args, **_kwargs):
        calls.append(1)
        return '{"ok": true}'

    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", _once)

    for _ in range(3):
        result = run_provider_prompt(
            "system",
            {"items": ["a"]},
            provider="claude_cli",
            model="claude-sonnet-5",
            connection=connection,
            kind="reference_plausibility",
            prompt_version="v1",
        )
        assert result == '{"ok": true}'

    assert len(calls) == 1


@pytest.mark.parametrize(
    "changed",
    [
        {"payload": {"items": ["b"]}},
        {"provider": "codex_cli"},
        {"model": "claude-opus-5"},
        {"prompt_version": "v2"},
        {"system_prompt": "a different instruction"},
    ],
)
def test_anything_that_could_change_the_answer_misses_the_cache(
    connection, monkeypatch: pytest.MonkeyPatch, changed: dict
) -> None:
    """A stale answer must never outlive the thing it was an answer about.

    Keyed only on the text, a cache would keep serving yesterday's verdict for a
    prompt that has since been fixed - quietly reintroducing the bug the fix
    removed. Each parameter here is one of those ways the answer could differ.
    """
    calls: list[str] = []

    def _record(_system, _payload, _model=""):
        calls.append(_model)
        return '{"ok": true}'

    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", _record)
    monkeypatch.setattr("app.services.ai_cli.run_codex_prompt", _record)

    base = {
        "system_prompt": "system",
        "payload": {"items": ["a"]},
        "provider": "claude_cli",
        "model": "claude-sonnet-5",
        "prompt_version": "v1",
    }
    second = {**base, **changed}

    run_provider_prompt(
        base["system_prompt"],
        base["payload"],
        provider=base["provider"],
        model=base["model"],
        connection=connection,
        kind="reference_plausibility",
        prompt_version=base["prompt_version"],
    )
    run_provider_prompt(
        second["system_prompt"],
        second["payload"],
        provider=second["provider"],
        model=second["model"],
        connection=connection,
        kind="reference_plausibility",
        prompt_version=second["prompt_version"],
    )

    assert len(calls) == 2


def test_a_failure_is_never_remembered(connection, monkeypatch: pytest.MonkeyPatch) -> None:
    """A check that could not run must be retried, not served as an answer."""
    from app.services import ai_cli

    attempts: list[int] = []

    def _fail(*_args, **_kwargs):
        attempts.append(1)
        raise ai_cli.ClaudeCLIError("the model host is unreachable")

    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", _fail)

    for _ in range(2):
        with pytest.raises(AIProviderError):
            run_provider_prompt(
                "system",
                {"items": ["a"]},
                provider="claude_cli",
                model="claude-sonnet-5",
                connection=connection,
                kind="reference_plausibility",
                prompt_version="v1",
            )

    # Asked twice, not once: the second call must not have been short-circuited.
    assert len(attempts) == 2
    assert ai_cache.cache_statistics(connection)["entries"] == 0


def test_a_malformed_answer_is_not_remembered_and_is_replaced(connection, monkeypatch: pytest.MonkeyPatch) -> None:
    """A truncated answer cached once would be served back for that input forever."""
    import json as _json

    answers = iter(['{"ok": true', '{"ok": true}'])
    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", lambda *_a, **_k: next(answers))
    call = dict(
        provider="claude_cli",
        model="claude-sonnet-5",
        connection=connection,
        kind="paper_crawl_query_plan",
        prompt_version="v1",
        validate=_json.loads,
    )
    with pytest.raises(ValueError):
        run_provider_prompt("system", {"topic": "t"}, **call)
    assert ai_cache.cache_statistics(connection)["entries"] == 0
    assert run_provider_prompt("system", {"topic": "t"}, **call) == '{"ok": true}'

    # A bad answer stored before validation existed is a miss, then overwritten.
    connection.execute("UPDATE ai_response_cache SET response_text = '{\"ok\"'")
    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", lambda *_a, **_k: '{"ok": false}')
    assert run_provider_prompt("system", {"topic": "t"}, **call) == '{"ok": false}'
    assert run_provider_prompt("system", {"topic": "t"}, **call) == '{"ok": false}'


def test_without_a_connection_the_check_still_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Caching is an optimisation, never a precondition for checking a draft."""
    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", lambda *_a, **_k: "out")

    assert (
        run_provider_prompt("s", {}, provider="claude_cli", model="m", connection=None) == "out"
    )


def test_hits_are_counted_for_the_administrator(
    connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The cost argument for caching should be visible rather than asserted."""
    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", lambda *_a, **_k: "out")

    for _ in range(3):
        run_provider_prompt(
            "s", {"x": 1}, provider="claude_cli", model="m",
            connection=connection, kind="claim_evidence", prompt_version="v1",
        )

    stats = ai_cache.cache_statistics(connection)
    assert stats["entries"] == 1
    # Three calls, one live: two were served from the cache.
    assert stats["hits"] == 2


def test_invalidation_can_target_one_kind(connection, monkeypatch: pytest.MonkeyPatch) -> None:
    """A cache with no way to clear it is a liability when a prompt is fixed."""
    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", lambda *_a, **_k: "out")

    for kind in ("reference_plausibility", "claim_evidence"):
        run_provider_prompt(
            "s", {"k": kind}, provider="claude_cli", model="m",
            connection=connection, kind=kind, prompt_version="v1",
        )

    assert ai_cache.invalidate(connection, kind="claim_evidence") == 1
    assert ai_cache.cache_statistics(connection)["entries"] == 1


# ---------------------------------------------------------------------------
# THE_COUNCIL
# ---------------------------------------------------------------------------


@pytest.fixture()
def fake_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A minimal council, so the tests do not depend on the real vault's contents."""
    souls = tmp_path / "THE_COUNCIL" / "SOULS"
    souls.mkdir(parents=True)
    for name in (*council.MEMBER_SOULS, council.CHAIRMAN_SOUL):
        (souls / f"{name}.md").write_text(f"# Council Soul: {name}\n", encoding="utf-8")
    monkeypatch.setattr(settings, "second_brain_vault_dir", str(tmp_path))
    return tmp_path


def test_a_detached_vault_means_no_council_rather_than_an_error(
    connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A degraded check, not a broken one."""
    monkeypatch.setattr(settings, "second_brain_vault_dir", "")

    assert council.council_available() is False
    assert (
        council.deliberate(
            connection,
            subject="s",
            question="q",
            evidence={},
            escalation_reason="r",
            config=CONFIG,
        )
        is None
    )


def test_every_member_is_consulted_and_kept(
    connection, fake_vault: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Storing only the synthesis would discard the disagreement that justified escalating."""
    monkeypatch.setattr(
        "app.services.ai_cli.run_structured_prompt",
        lambda _s, _p, _m="": "a response",
    )

    verdict = council.deliberate(
        connection,
        subject="Smith, J. (2021). A paper.",
        question="Does this source exist?",
        evidence={"reference": {"title": "A paper"}},
        escalation_reason="indeterminate",
        config=CONFIG,
        submission_id=None,
    )

    assert verdict is not None
    assert verdict.status == "complete"
    assert [member["soul"] for member in verdict.member_responses] == list(council.MEMBER_SOULS)
    assert verdict.chairman_verdict == "a response"

    stored = connection.execute("SELECT * FROM council_deliberations").fetchall()
    assert len(stored) == 1
    # The members survive in the record, not just the Chairman's conclusion.
    assert len(json.loads(json.dumps(stored[0]["member_responses"]))) == 4


def test_a_council_failure_never_fails_the_caller(
    connection, fake_vault: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The reference has already been assessed; losing an opinion must not lose the run."""
    from app.services import ai_cli

    def _fail(*_args, **_kwargs):
        raise ai_cli.ClaudeCLIError("unavailable")

    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", _fail)

    assert (
        council.deliberate(
            connection,
            subject="s",
            question="q",
            evidence={},
            escalation_reason="r",
            config=CONFIG,
        )
        is None
    )
    # Recorded as failed rather than vanishing: an escalation that left no trace
    # would be indistinguishable from one that never happened.
    stored = connection.execute("SELECT status FROM council_deliberations").fetchall()
    assert [row["status"] for row in stored] == ["failed"]


def test_members_without_a_chairman_are_partial_not_complete(
    connection, fake_vault: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unresolved disagreement must be visible as such.

    Members spoke but nobody synthesised, so the supervisor is the one doing the
    resolving - reading that as a finished deliberation would overstate it.
    """
    monkeypatch.setattr(
        "app.services.ai_cli.run_structured_prompt", lambda _s, _p, _m="": "a response"
    )
    monkeypatch.setattr(council, "_read_soul", lambda name: None if name == "Chairman" else "soul")

    verdict = council.deliberate(
        connection,
        subject="s",
        question="q",
        evidence={},
        escalation_reason="r",
        config=CONFIG,
    )

    assert verdict is not None
    assert verdict.status == "partial"
    assert verdict.chairman_verdict is None


def test_deliberations_are_cached_like_every_other_call(
    connection, fake_vault: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Escalating the same unchanged reference twice must not cost six calls twice."""
    calls: list[int] = []

    def _count(*_args, **_kwargs):
        calls.append(1)
        return "a response"

    monkeypatch.setattr("app.services.ai_cli.run_structured_prompt", _count)

    for _ in range(2):
        council.deliberate(
            connection,
            subject="same subject",
            question="same question",
            evidence={"reference": {"title": "A paper"}},
            escalation_reason="indeterminate",
            config=CONFIG,
        )

    # Four members plus a chairman, once. The second deliberation was free.
    assert len(calls) == 5
