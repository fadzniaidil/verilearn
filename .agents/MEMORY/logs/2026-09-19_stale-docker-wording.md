# 2026-09-19 — Removing stale Docker wording

Noticed while answering "is the Claude CLI usable?": the live provider-test
message still told the operator the CLI does not run "inside the Docker backend
container", but Docker was removed from this repo in the claude-cli-only change.
There is no `docker-compose.yml` and no `Dockerfile`. The advice pointed at
something that no longer exists.

Suite: **253 passed**. Frontend build and lint clean.

## Five places, not one

The reported line was user-facing, but the same stale framing had spread:

| File | What it said |
| --- | --- |
| `services/ai_settings.py:126` | the provider-test success message (**user-facing**) |
| `services/ai_settings.py:8` | module docstring |
| `services/ai_cli.py:21` | operational caveats |
| `components/admin/AISettingsPanel.tsx:128` | admin UI warning (**user-facing**) |
| `docs/development-plan.md:146` | claimed Docker run instructions are documented |

That last one was the worst: it promised instructions for a setup the repo does
not have.

The rewording states the constraint positively — the CLI must be installed and
signed in on the machine running the backend — and gives the reason the project
has no container runtime rather than referring to an image that is gone. The
admin panel now also says what happens on a host without it: verification
reports itself unavailable rather than passing unchecked references as clean.

The provider-test message now reads:

> The local Claude CLI responded. It runs on the machine hosting the backend and
> uses that machine's signed-in Claude Code session, so this result only vouches
> for this host.

That last clause matters: a green test proves *this* host, not a deployment.

## Deliberately left alone

- `migrations/029_claude_cli_only_provider.sql:8` — a migration comment
  recording what was checked at the time. Migrations are immutable and the tense
  is historical, so it is correct as written.
- `MEMORY.md:40` — a historical note about the rename.
- `CLAUDE.md:100` — the rule "do not add Docker back without the user explicitly
  asking". Still in force; it needs the word.
- `scripts/rehome_storage_paths.py` — repairs paths left by a previous container
  deployment. Accurate history.
- `container-title` in tests — a Crossref field name, unrelated.

## Verification

- `uv run pytest` → 253 passed; `npm run build`, `npm run lint` clean.
- Live `POST /api/admin/ai-settings/test` returns the new message with
  `success: true`.
