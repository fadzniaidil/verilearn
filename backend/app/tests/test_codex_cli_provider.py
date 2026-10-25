"""Tests for the local Codex CLI provider and the provider dispatcher.

Codex was added beside Claude Code, so the behaviours worth pinning are the ones
that differ between them and the ones that must not:

- the argv is Codex's own, including the sandbox that keeps an agentic CLI away
  from the filesystem;
- `--model` is omitted when no model is configured, which is what makes Codex
  work on an account whose model list is restricted;
- untrusted student text goes on stdin, never into a command line;
- a failure raises, so nothing a caller receives can be mistaken for a clean
  assessment;
- the dispatcher sends work to the CLI that was actually selected.

`subprocess.run` is stubbed throughout. A test that shells out to the real
binary would be slow, would depend on a signed-in session, and would answer
differently on every machine.
"""

import subprocess

import pytest

from app.services import ai_cli
from app.services.ai_settings import AIProviderError, RuntimeAIConfig, run_provider_prompt

CODEX_CONFIG = RuntimeAIConfig("codex_cli", "", True)


def _fake_run(captured: dict, *, stdout: str = "", returncode: int = 0, raises=None):
    def _run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        if raises is not None:
            raise raises
        return subprocess.CompletedProcess(command, returncode, stdout=stdout, stderr="")

    return _run


def test_codex_is_invoked_non_interactively_and_sandboxed(monkeypatch: pytest.MonkeyPatch) -> None:
    """The sandbox is the tool restriction: Codex has no --disallowed-tools.

    Reference text comes from a student's bibliography and is untrusted, so an
    agentic CLI that could write files or run commands is an injection target.
    `read-only` is the tightest policy Codex offers that still runs.
    """
    captured: dict = {}
    monkeypatch.setattr(subprocess, "run", _fake_run(captured, stdout='{"ok": true}'))

    ai_cli.run_codex_prompt("system", {"items": []}, "gpt-5.1-codex")

    command = captured["command"]
    assert command[1] == "exec"
    assert "--sandbox" in command and command[command.index("--sandbox") + 1] == "read-only"
    # The backend's working directory is not guaranteed to be a repository.
    assert "--skip-git-repo-check" in command
    # `-` makes Codex read the prompt from stdin.
    assert command[-1] == "-"
    assert captured["kwargs"]["shell"] is False


def test_a_blank_model_omits_the_flag_entirely(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fix that makes Codex usable on a restricted account.

    Which models a Codex account may use varies: every name tried on the
    development machine was rejected with a 400 while the account's own
    configured default worked. Omitting `--model` lets Codex read
    `~/.codex/config.toml`, which is by definition a model it can use.
    """
    captured: dict = {}
    monkeypatch.setattr(subprocess, "run", _fake_run(captured, stdout='{"ok": true}'))
    monkeypatch.setattr(ai_cli.settings, "codex_cli_model", "")

    ai_cli.run_codex_prompt("system", {"items": []}, "")

    assert "--model" not in captured["command"]


def test_a_named_model_is_passed_through(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}
    monkeypatch.setattr(subprocess, "run", _fake_run(captured, stdout='{"ok": true}'))

    ai_cli.run_codex_prompt("system", {"items": []}, "gpt-5.1-codex")

    command = captured["command"]
    assert command[command.index("--model") + 1] == "gpt-5.1-codex"


def test_student_text_never_reaches_the_command_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """Codex has no --append-system-prompt, so the prompt goes on stdin.

    This is the property that keeps a thesis bibliography from becoming shell
    input. It is checked explicitly because the alternative - passing the prompt
    as an argument - is the obvious way to write this and the wrong one.
    """
    captured: dict = {}
    monkeypatch.setattr(subprocess, "run", _fake_run(captured, stdout='{"ok": true}'))

    injected = "Smith, J. (2021); rm -rf / #"
    ai_cli.run_codex_prompt("system prompt", {"items": [injected]}, "")

    assert not any(injected in part for part in captured["command"])
    assert injected in captured["kwargs"]["input"]
    # The system prompt travels with it rather than in argv.
    assert "system prompt" in captured["kwargs"]["input"]


def test_stdout_is_the_answer_with_no_envelope(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unlike Claude's --output-format json, Codex prints the answer plainly.

    Its session preamble and warnings go to stderr, so stdout needs no
    unwrapping - but a Markdown fence is still stripped, because a model may add
    one despite being told not to.
    """
    captured: dict = {}
    monkeypatch.setattr(
        subprocess,
        "run",
        _fake_run(captured, stdout='```json\n{"ok": true}\n```\n'),
    )

    assert ai_cli.run_codex_prompt("system", {"items": []}, "") == '{"ok": true}'


@pytest.mark.parametrize(
    "failure",
    [
        {"returncode": 1},
        {"stdout": "   "},
        {"raises": FileNotFoundError()},
        {"raises": subprocess.TimeoutExpired(cmd="codex", timeout=1)},
    ],
)
def test_every_failure_raises_rather_than_returning_nothing(
    monkeypatch: pytest.MonkeyPatch, failure: dict
) -> None:
    """An absent assessment must never look like a clean one.

    A rejected model, an expired session, a missing binary and a hang all arrive
    here differently; every one of them has to stop the caller rather than hand
    back an empty result it might treat as "nothing wrong found".
    """
    monkeypatch.setattr(subprocess, "run", _fake_run({}, **failure))

    with pytest.raises(ai_cli.CodexCLIError):
        ai_cli.run_codex_prompt("system", {"items": []}, "")


def test_the_dispatcher_sends_work_to_the_selected_cli(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The point of the provider setting: it has to actually change the binary."""
    called: list[str] = []

    def _codex(*_args, **_kwargs):
        called.append("codex")
        return "codex-out"

    def _claude(*_args, **_kwargs):
        called.append("claude")
        return "claude-out"

    monkeypatch.setattr(ai_cli, "run_codex_prompt", _codex)
    monkeypatch.setattr(ai_cli, "run_structured_prompt", _claude)

    assert run_provider_prompt("s", {}, provider="codex_cli", model="") == "codex-out"
    assert (
        run_provider_prompt("s", {}, provider="claude_cli", model="claude-sonnet-5")
        == "claude-out"
    )
    assert called == ["codex", "claude"]


def test_an_unknown_provider_falls_back_to_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    """A settings row from a newer build must not silently skip the check.

    Falling back to a working CLI keeps drafts being checked; the alternative -
    raising - would turn an unrecognised name into every submission going
    unverified.
    """
    monkeypatch.setattr(ai_cli, "run_structured_prompt", lambda *_a, **_k: "claude-out")

    assert run_provider_prompt("s", {}, provider="something_new", model="m") == "claude-out"


@pytest.mark.parametrize(
    "error",
    [ai_cli.ClaudeCLIError("claude is down"), ai_cli.CodexCLIError("codex is down")],
)
def test_both_cli_errors_surface_as_one_provider_error(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    """Callers degrade on one exception type, so neither CLI can be missed.

    If each CLI raised only its own error, a caller catching one would let the
    other escape - and an escaped error in the verification run means a stage
    that silently never happened.
    """

    def _raise(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(ai_cli, "run_codex_prompt", _raise)
    monkeypatch.setattr(ai_cli, "run_structured_prompt", _raise)

    with pytest.raises(AIProviderError) as raised:
        run_provider_prompt("s", {}, provider="codex_cli", model="")

    # The reason survives: an administrator needs to know which CLI failed and why.
    assert "is down" in str(raised.value)


def test_codex_availability_is_presence_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whether the session is signed in is not knowable from the filesystem.

    Reporting a signed-out CLI as available would be a lie that only surfaces
    when a student's draft fails to be checked; Test connection is what proves
    the rest.
    """
    # A bare name, so the lookup goes through PATH regardless of a local .env
    # that pins CODEX_CLI_PATH to an absolute path.
    monkeypatch.setattr(ai_cli.settings, "codex_cli_path", "codex")
    monkeypatch.setattr(ai_cli.shutil, "which", lambda _name: "/usr/local/bin/codex")
    assert ai_cli.codex_cli_available() is True

    monkeypatch.setattr(ai_cli.shutil, "which", lambda _name: None)
    assert ai_cli.codex_cli_available() is False
