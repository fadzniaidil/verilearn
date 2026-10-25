"""Run an assessment through a locally installed coding CLI.

An alternative to the HTTP providers for local development and demos: it needs
no API key because it uses the CLI's own signed-in session. That convenience is
also its limit — see the caveats below before reaching for it in a deployment.

Security notes, in order of how badly each would bite:

- The prompt payload contains student-derived text. It is passed on **stdin**
  and never interpolated into a shell command; the process is spawned from an
  argv list with `shell=False`. Nothing here can become shell syntax.
- Tools are explicitly disallowed. Without this, text lifted from a thesis
  bibliography could talk an agentic CLI into reading files or running commands.
  The model is left with exactly one capability: return text.
- The call is bounded by a timeout. A hung subprocess would otherwise pin a
  request thread indefinitely.

Operational caveats:

- The `claude` binary must exist and be signed in **in the process that runs the
  backend**, so this provider only works when the backend runs on a host with
  Claude Code installed and signed in. That constraint is why the project has no
  container runtime - a containerised backend cannot reach a signed-in CLI.
- It bills the CLI's own account and reloads its full system context on every
  call, which makes it markedly more expensive per assessment than the API.
- It offers no schema-enforced structured output, so the response is validated
  against the same Pydantic model as the API providers and rejected if it does
  not conform.

Two CLIs are supported, Claude Code and Codex. They are the same shape - a local
binary, spawned as a subprocess, authenticating through its own signed-in
session - which is why both are acceptable here while the HTTP providers
removed in migration 029 are not. Every note above applies to both; only the
argv and the output parsing differ, and each is kept in its own function so
neither CLI's quirks leak into the other.
"""

import json
import os
import shutil
import subprocess

from app.core.config import settings

# The model is left with no capability except returning text: student-supplied
# reference text is untrusted, and an agentic CLI with tools is an injection target.
DISALLOWED_TOOLS = [
    "Bash",
    "Edit",
    "Write",
    "Read",
    "Glob",
    "Grep",
    "WebFetch",
    "WebSearch",
    "Task",
    "NotebookEdit",
]


class ClaudeCLIError(RuntimeError):
    """The CLI could not be run, timed out, or returned something unusable."""


def cli_binary_available() -> bool:
    """Whether the configured Claude CLI binary can be found on this host.

    A cheap resolution check, not a live call: this runs on every review page
    load, and `test_ai_connection` already exists for the expensive answer.

    It deliberately does NOT prove the CLI is signed in - only that the binary
    is there. So a False is conclusive ("this host cannot run the check") while
    a True is not a guarantee. Callers must keep treating a failed assessment as
    a check that did not run.
    """
    configured = settings.claude_cli_path
    if os.path.sep in configured or (os.path.altsep and os.path.altsep in configured):
        # An explicit path: check it directly rather than searching PATH.
        return os.path.isfile(configured) and os.access(configured, os.X_OK)
    return shutil.which(configured) is not None


def run_structured_prompt(system_prompt: str, payload: dict, model: str = "") -> str:
    """Send `payload` as JSON on stdin and return the model's raw text response.

    Raises ClaudeCLIError on any failure, so callers degrade explicitly rather
    than treating an absent assessment as a clean result.
    """
    command = [
        settings.claude_cli_path,
        "--print",
        "--output-format",
        "json",
        "--model",
        model or settings.claude_cli_model,
        "--disallowed-tools",
        *DISALLOWED_TOOLS,
        "--append-system-prompt",
        system_prompt,
    ]

    try:
        completed = subprocess.run(  # noqa: S603 - argv list, shell=False, untrusted data on stdin
            command,
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            timeout=settings.claude_cli_timeout_seconds,
            check=False,
            shell=False,
        )
    except FileNotFoundError as exc:
        raise ClaudeCLIError(
            f"The Claude CLI was not found at '{settings.claude_cli_path}'"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ClaudeCLIError("The Claude CLI timed out") from exc

    if completed.returncode != 0:
        # stderr can echo the prompt, which carries student text, so it is not logged.
        raise ClaudeCLIError(f"The Claude CLI exited with status {completed.returncode}")

    try:
        envelope = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ClaudeCLIError("The Claude CLI returned unparsable output") from exc

    if envelope.get("is_error"):
        raise ClaudeCLIError("The Claude CLI reported an error")

    result = envelope.get("result")
    if not isinstance(result, str) or not result.strip():
        raise ClaudeCLIError("The Claude CLI returned no result text")

    return _strip_code_fence(result)


def _strip_code_fence(text: str) -> str:
    """Unwrap a ```json fence if the model added one despite being told not to."""
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped
    without_open = stripped.split("\n", 1)[-1]
    closing = without_open.rfind("```")
    return (without_open[:closing] if closing != -1 else without_open).strip()


class CodexCLIError(RuntimeError):
    """Codex could not produce an assessment.

    Separate from `ClaudeCLIError` so a failure names the CLI that actually
    failed: told "the CLI failed" with two installed, an administrator cannot
    tell which one to go and fix.
    """


def run_codex_prompt(system_prompt: str, payload: dict, model: str = "") -> str:
    """The Codex equivalent of `run_structured_prompt`.

    Differences from Claude Code, all discovered by running it rather than read
    from documentation:

    - the subcommand is `exec`, and `-` makes it read the prompt from stdin;
    - `--sandbox read-only` is the tool restriction. Codex has no
      `--disallowed-tools`, and read-only is the tightest policy it offers that
      still runs. Student-derived text is untrusted, so the model must not be
      able to write or execute anything;
    - `--skip-git-repo-check` is required because the backend's working
      directory is not guaranteed to be a repository;
    - the session preamble, warnings and hook chatter all go to **stderr**, so
      stdout is the answer alone. There is no JSON envelope to unwrap.

    The system prompt is prepended to the payload on stdin rather than passed as
    a flag: Codex has no `--append-system-prompt`, and putting it in argv would
    be the one place student-derived text could reach a command line.
    """
    binary = settings.codex_cli_path
    command = [binary, "exec"]

    # Omitted rather than guessed when no model is configured: Codex then uses
    # the one in `~/.codex/config.toml`, which is by definition a model this
    # account can use. Naming a model the account lacks is rejected with a 400
    # at the request - observed with `gpt-5.1-codex` on a ChatGPT account whose
    # configured default worked.
    chosen = (model or settings.codex_cli_model).strip()
    if chosen:
        command += ["--model", chosen]

    command += ["--sandbox", "read-only", "--skip-git-repo-check", "-"]

    stdin = f"{system_prompt}\n\n{json.dumps(payload, ensure_ascii=False)}"

    try:
        completed = subprocess.run(  # noqa: S603 - argv list, shell=False, untrusted data on stdin
            command,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=settings.codex_cli_timeout_seconds,
            check=False,
            shell=False,
        )
    except FileNotFoundError as exc:
        raise CodexCLIError(f"The Codex CLI was not found at '{binary}'") from exc
    except subprocess.TimeoutExpired as exc:
        raise CodexCLIError("The Codex CLI timed out") from exc

    if completed.returncode != 0:
        # Codex reports a rejected model or an expired session as a non-zero
        # exit with the reason on stderr. stderr can echo the prompt, which
        # carries student text, so only the status is surfaced.
        raise CodexCLIError(f"The Codex CLI exited with status {completed.returncode}")

    result = completed.stdout.strip()
    if not result:
        raise CodexCLIError("The Codex CLI returned no output")

    return _strip_code_fence(result)


def codex_cli_available() -> bool:
    """Is the Codex binary resolvable from the process running the backend?

    Presence only. Whether the session is signed in, and whether the account may
    use the configured model, are answered by Test connection - both fail at the
    request, not at the filesystem.
    """
    binary = settings.codex_cli_path
    if os.path.sep in binary:
        return os.path.exists(binary)
    return shutil.which(binary) is not None
