# 2026-06-02 What Changed

## Logging Convention Added

Changed files:

- `AGENTS.md`
- `MEMORY.md`
- `.logs/2026-06-02_whatchanges.md`

Summary:

- Added project rule that future changes should be recorded in `.logs/`.
- Log file naming pattern: `<YYYY-MM-DD>_whatchanges.md`.
- Log entries should include changed files, summary, verification, and remaining notes.

Verification:

- Confirmed `.logs/2026-06-02_whatchanges.md` was created.

## Project Planning and Guidance

Changed files:

- `docs/project-plan.md`
- `docs/development-plan.md`
- `docs/database-plan.md`
- `AGENTS.md`
- `MEMORY.md`
- `.agents/SOULS/*`
- `.agents/SKILLS/*`

Summary:

- Created the main HITL-SVF project plan from the source diagram.
- Added development guidance for React.js, Vite, Tailwind CSS, FastAPI, Python 3.12, and raw SQL persistence.
- Added a database plan covering Postgres direction, table design, migrations, indexes, audit events, status values, and privacy.
- Added project souls and skills for frontend, backend, HITL review, reference verification, database work, and QA/audit.
- Recorded the decision to avoid SQLAlchemy/ORMs and use explicit raw SQL with parameterized queries.

Verification:

- Reviewed generated Markdown files for structure and consistency.

Notes:

- Node.js target is 26, but local runtime observed earlier was Node.js `v22.22.2`.
- Python target is 3.12.

## Milestone 1: Project Setup

Changed files:

- `backend/pyproject.toml`
- `backend/README.md`
- `backend/app/main.py`
- `backend/app/api/routes/health.py`
- `backend/app/core/config.py`
- `backend/app/schemas/health.py`
- `backend/app/tests/test_health.py`
- `backend/app/db/README.md`
- `frontend/package.json`
- `frontend/vite.config.ts`
- `frontend/src/App.tsx`
- `frontend/src/api/health.ts`
- `frontend/src/index.css`
- `.gitignore`
- `.nvmrc`
- `.python-version`

Summary:

- Created FastAPI backend app structure.
- Added `GET /api/health`.
- Added CORS and Vite proxy support.
- Created Vite React TypeScript frontend with Tailwind CSS.
- Added frontend API health check badge.
- Added root ignore rules for generated files and local environments.

Verification:

- `cd backend && uv run pytest`
- `cd frontend && npm run build`
- `cd frontend && npm run lint`
- Live health check returned `{"status":"ok","service":"hitl-svf-backend"}`.

Notes:

- Frontend dev server used port `5174` because `5173` was occupied.

## Milestone 2: Submission and Upload Flow

Changed files:

- `backend/pyproject.toml`
- `backend/README.md`
- `backend/app/main.py`
- `backend/app/core/config.py`
- `backend/app/db/connection.py`
- `backend/app/db/migrate.py`
- `backend/app/db/migrations/001_initial_schema.sql`
- `backend/app/api/routes/submissions.py`
- `backend/app/schemas/submissions.py`
- `backend/app/services/submissions.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/App.tsx`
- `frontend/src/api/submissions.ts`
- `.gitignore`

Summary:

- Implemented local PostgreSQL persistence with raw SQL.
- Added migration runner that creates the local database when possible.
- Added initial schema for `users`, `submissions`, `thesis_versions`, `audit_events`, and `schema_migrations`.
- Added `POST /api/submissions`.
- Added `POST /api/submissions/{id}/versions`.
- Added `GET /api/submissions/{id}`.
- Added upload storage under `backend/storage/uploads`, ignored by git.
- Added student submission form, thesis file upload control, submission status display, and version list in the frontend.

Verification:

- `cd backend && uv run python -m app.db.migrate`
- `cd backend && uv run pytest`
- `cd frontend && npm run build`
- `cd frontend && npm run lint`
- Live API smoke test created a sample submission and uploaded version 1.
- Confirmed local Postgres tables: `audit_events`, `schema_migrations`, `submissions`, `thesis_versions`, `users`.

Notes:

- Local PostgreSQL role detected and used: `root`.
- Default database URL: `postgresql://root@localhost:5432/hitl_svf`.
- Test database URL: `postgresql://root@localhost:5432/hitl_svf_test`.

