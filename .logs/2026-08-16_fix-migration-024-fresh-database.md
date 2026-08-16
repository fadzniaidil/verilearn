# 2026-08-16 — Fix migration 024 on fresh databases

## Changed files

- `backend/app/db/migrations/024_drop_legacy_research_library_requirements.sql`

## What changed

Migration 024 unconditionally ran
`ALTER TABLE research_library_papers ALTER COLUMN crawler_paper_id DROP NOT NULL,
ALTER COLUMN source_db DROP NOT NULL`. Those columns only exist on databases that
applied the *early* version of 020; on any database built from the current 020
schema (provenance lives in `research_library_sources`) the statement raised
`UndefinedColumn`, which aborted `run_migrations()` in the FastAPI lifespan and
killed backend startup.

The migration now wraps each relaxation in a `DO $$ ... $$` block guarded by an
`information_schema.columns` check, matching the pattern already used in 021. It
is a no-op on fresh databases and unchanged in effect on legacy ones.

## Verification

- `docker compose up -d` — db healthy, backend and frontend up.
- Backend logs: `Application startup complete.` (migrations ran clean).
- `GET /api/health` → `{"status":"ok","service":"hitl-svf-backend"}`.
- Frontend dev server at `http://localhost:5173/` → HTTP 200.

## Notes / risks

- No schema change on fresh databases; legacy databases still get the NOT NULL
  constraints dropped.
- Other migrations were not audited for the same unconditional-legacy-fixup
  pattern.
