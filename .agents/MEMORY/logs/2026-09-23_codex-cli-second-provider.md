# 2026-09-23 — Codex CLI as a second provider, switchable from admin

## Why this is allowed

Migration 029 removed the HTTP providers and that decision stands. Codex is a different
shape: a **local binary, driven as a subprocess, authenticating through its own signed-in
session**. The application still stores no API key, and the "no container runtime" constraint
is unchanged — both CLIs must be installed and signed in on the host running the backend.

## Changed files

- `db/migrations/036_codex_cli_provider.sql` — provider CHECK now allows `codex_cli`; new
  `models JSONB` remembering a model per provider, backfilled from the existing `model`.
  `model` stays the *active* provider's model so every existing reader is untouched.
- `services/ai_cli.py` — `run_codex_prompt`, `CodexCLIError`, `codex_cli_available`. Kept as
  its own function rather than branching inside the Claude one: the argv and the output
  parsing genuinely differ, and neither CLI's quirks should leak into the other.
- `services/ai_settings.py` — `PROVIDERS`, `PROVIDER_LABELS`, `default_model_for`, and
  `run_provider_prompt`, the single place the provider choice becomes a subprocess. Both CLI
  errors are re-raised as `AIProviderError` so no caller can catch one and silently miss the
  other — that would turn an unavailable provider into an assessment that never happened.
- `services/references/ai_plausibility.py`, `services/claims/ai_provider.py` — call the
  dispatcher; `_assess_with_claude_cli` renamed `_assess_with_cli`.
- `core/config.py` — `codex_cli_path`, `codex_cli_model` (blank), `codex_cli_timeout_seconds`.
- `schemas/admin.py`, `api/admin.ts`, `components/admin/AISettingsPanel.tsx` — provider is a
  select; switching restores that provider's remembered model; the warning names the right
  binary.

## What running it actually taught

Everything below came from running the CLI, not from documentation:

- The subcommand is `codex exec`, with `-` to read the prompt from stdin.
- **The session preamble, warnings and hook chatter all go to stderr**, so stdout is the
  answer alone. There is no JSON envelope to unwrap, unlike Claude's `--output-format json`.
- There is no `--disallowed-tools`. `--sandbox read-only` is the tightest policy that still
  runs, and it is what keeps untrusted student text from reaching a writable agent.
- `--skip-git-repo-check` is required: the backend's working directory is not guaranteed to
  be a repository.
- There is no `--append-system-prompt`, so the system prompt is prepended to the payload on
  **stdin**. Putting it in argv would be the one place student-derived text reached a command
  line.
- **Model names are account-scoped and do not follow the API's.** `gpt-5.1-codex`,
  `gpt-5.1`, `gpt-5`, `o4-mini` and `gpt-5.1-codex-mini` were all rejected with a 400; every
  one was a guess. The real list comes from `codex`'s own Select Model screen:
  `gpt-6-astra` (most capable), `gpt-6-sol`, `gpt-6-luna`, `gpt-5.6-sol`, `gpt-5.6-terra`,
  `gpt-5.6-luna`, `gpt-5.5`. **Read it from the CLI rather than guessing.**
  `codex_cli_model` still defaults to **blank**, with `--model` omitted entirely when unset —
  Codex then uses `~/.codex/config.toml`, which is by definition a model the account can use,
  and that stays the safe default on an unknown host.

## Verification

Against the running stack: switched to `codex_cli` with a blank model, Test connection
returned *"Local Codex CLI responded"*; switched back to `claude_cli` and the remembered
`claude-sonnet-5` was restored. In the browser the select changes the model field, its hint,
and the binary named in the warning; switching back restored `claude-sonnet-5` in the input.

One bug found by running it: `get_ai_settings` read `row["models"]` without adding it to the
SELECT — a 500 on every read of the settings. Caught from the backend log, not from tests.

## Follow-up: model select, and Codex tests

- `AISettingsPanel` — **Model is a select too**, options per provider, taken from each CLI
  rather than guessed. A stored value this build does not know is kept as an option labelled
  "current", so upgrading the app never silently switches a deployment to a different model.
  The cost is that a brand-new model name now needs a code change; a combo box would fix that
  if it becomes a nuisance.
- `tests/test_codex_cli_provider.py` (new, 14 tests) — argv shape and sandbox; `--model`
  omitted when blank; a named model passed through; **student text on stdin, never in argv**
  (asserted with an injection-shaped string); stdout used with no envelope but a fence still
  stripped; all four failure modes raising (non-zero exit, empty output, missing binary,
  timeout); the dispatcher routing to the selected CLI; an unknown provider falling back to
  Claude rather than skipping the check; both CLI errors surfacing as one `AIProviderError`
  with the reason intact.
- `tests/test_auto_verification.py` — its fixture stubbed `run_structured_prompt` on modules
  that now import `run_provider_prompt`, which the dispatcher change broke (282 passed,
  3 errors). Now stubs the dispatcher instead: one chokepoint rather than three.

Verified after the change: `gpt-6-luna` set explicitly through the API, Test connection
returned "Local Codex CLI responded". Full suite **299 passed**.

## Notes and remaining risks
- The provider is global, not per submission. Two drafts checked under different CLIs are not
  distinguishable from the settings row alone — though `evidence_json` on each assessment
  does record the provider and model that produced it.
- Codex reloads its full context per call like Claude does, so cost per assessment is
  comparable; neither is cheap.
