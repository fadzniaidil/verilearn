# 2026-08-24 — Claude Code CLI as the only AI provider, and Docker removed

## Goal

Two related requests: drop every HTTP AI provider in favour of the local Claude Code CLI,
then remove Docker from the project. The second follows from the first — a containerised
backend cannot reach a signed-in CLI, so keeping Docker would have kept AI verification
permanently unavailable in the deployment path.

## Part 1 — Claude CLI only

Removed the OpenAI, Anthropic, and Ollama HTTP paths from
`services/claims/ai_provider.py` and `services/references/ai_plausibility.py`, and every
setting behind them (`OPENAI_*`, `ANTHROPIC_*`, `OLLAMA_*`, `AI_SETTINGS_ENCRYPTION_KEY`).

`RuntimeAIConfig` lost its `api_key` field entirely; readiness is now just `enabled`. The
application stores, transmits, and encrypts no AI credential of any kind.

Migration `029_claude_cli_only_provider.sql` pins `ai_provider_settings.provider` to
`claude_cli` and drops `encrypted_api_key`. Verified before writing it that no row in either
database held a key, so it destroyed no data. An unused column holding secrets is a liability,
not an asset.

**API shape change, stated explicitly:** `AIProviderSettingsDetail` no longer returns
`api_key_configured` or `encryption_configured`, and `AIProviderSettingsUpdate` no longer
accepts `api_key`. The admin panel was updated in the same change — it now has no provider
picker and no key field.

Tests for the removed providers were rewritten against the CLI path
(`test_claim_ai_provider.py`), keeping the contracts that matter: disabled yields nothing,
only bounded metadata is transmitted, malformed or incomplete responses are rejected.

## Part 2 — Docker removed

Deleted `docker-compose.yml`, both `Dockerfile`s, all `.dockerignore` files, and
`frontend/nginx.conf`. Updated `.env.example`, `ARCHITECTURE.md`, `MEMORY.md`, `CLAUDE.md`,
`frontend/README.md`, `frontend/vite.config.ts`, and a stale test comment.

### Data preserved before deletion

The running stack held real work in Docker volumes. Nothing was removed until it was safe:

1. `pg_dump` of the container database → `backups/verilearn-docker-20260824.sql` (8.4 MB).
2. Restored into local PostgreSQL: 1 submission, 6 thesis versions, 948 references.
3. Copied 142 files (15.7 MB) out of the `verilearn_backend-storage` volume into
   `backend/storage/`, including the real `PD_DRAFT.docx` and the Second Brain corpus.
4. `docker compose down` only — **the named volumes still exist and were not deleted.**
   Remove them manually with `docker volume rm verilearn_postgres-data
   verilearn_backend-storage` once the local setup is trusted.

### Stale absolute paths

`thesis_versions.file_path` and `markdown_path` are stored absolute and pointed at the
container's `/app/storage`. After the move they resolved to nothing, and the failure mode was
silent: the draft parsed to **zero references** and looked empty rather than broken.

`app/scripts/rehome_storage_paths.py` fixes it — dry-run by default, `--apply` to write,
leaves any row whose file is missing at the new location untouched rather than writing a
path that also does not resolve. Kept as a script rather than a migration because only a
database with container history needs it, and no migration could know the host path.

## Verification

- 140 backend tests pass; frontend build and lint clean.
- Backend runs natively (`uv run uvicorn`) against local PostgreSQL; frontend `npm run dev`
  serves and proxies `/api` correctly.
- **AI verification ran for the first time on a real thesis**, which Docker made impossible.
  79 references: 69 confirmed by Crossref, 10 assessed for fabrication, **0 falsely flagged**.
  The model correctly explained each: online-first vs print year conflicts, arXiv/DataCite
  DOIs outside Crossref, ResearchGate preprints — and, notably, identified several as
  *citation-parser extraction artifacts* (truncated DOI suffixes, DOI fragments landing in
  the title field) rather than blaming the student. Run took ~50s.
- UI confirmed showing the result panel with the correct counts.

## Follow-up worth doing

- The plausibility output surfaced a **real parser bug**: the DOCX citation extractor
  truncates DOI suffixes and sometimes splits a DOI into the title field. That degrades
  Crossref matching too, so fixing it would raise the confirmed count.
- `.env.example` now documents `DATABASE_URL` instead of the Compose `POSTGRES_*` variables.
- No CI configuration referenced Docker, so nothing needed changing there.

---

## Follow-up: "Scoring and routing could not run (KeyError)"

Reported after the above landed. It was a bug I introduced with the plausibility feature —
the same mistake I had already found and fixed in `services/parsing/documents.py`, missed in
a second place.

`_references_with_latest_verifications` selected the newest `reference_verifications` row per
reference **regardless of source**. Once the AI pass began writing its own rows, that newer
row shadowed the Crossref one, and its status (`likely_genuine` / `likely_fabricated` /
`indeterminate`) was not a key in `_existence_points`' lookup table — so scoring raised
`KeyError` and aborted for any submission that had been through the fabrication check.

Fixed in `services/scoring/routing.py`:

- The verification join is now scoped to `source = 'crossref'`, restoring the original
  rubric semantics exactly. A second LATERAL join exposes the AI verdict separately as
  `plausibility_status`.
- `_existence_points` now takes the whole reference and integrates the AI verdict
  deliberately instead of by accident: `likely_fabricated` collapses existence to 0.0 and
  always flags `possible_ai_hallucination` + `requires_human_review`; `likely_genuine`
  partially rehabilitates an unconfirmed reference but is capped at 3.0 so it can never
  reach a verified score; `indeterminate` changes nothing.
- An unrecognised status now scores conservatively (1.0) and adds an
  `unknown_verification_status` flag instead of crashing a whole run.

Also fixed the reason this was hard to diagnose: `verification_run.py` reported only
`type(exc).__name__`, so a bare "KeyError" reached the student with no location and nothing
in the logs. `_record_failure` now writes the full traceback via `logger.exception` while
keeping the student-facing note free of internals.

Tests: five new cases in `test_scoring_routing.py` covering the regression directly, the
fabrication and genuine adjustments, and indeterminate being a no-op. 144 tests pass.

Verified live: full `/verify` run on the 79-reference thesis returns `stages_failed: []`,
scores 13/20, medium risk, routed to human review and queued.
