# 2026-06-07 Local PostgreSQL Migration

## Changed Files

- `backend/README.md`
- `MEMORY.md`
- `.logs/2026-06-07_local-postgres-migration.md`

## What Changed

- Applied all backend SQL migrations to the local PostgreSQL database at `postgresql://root@localhost:5432/hitl_svf`.
- Confirmed migrations `001_initial_schema.sql` through `012_markdown_parser_engine.sql` are recorded in `schema_migrations`.
- Documented the default local PostgreSQL migration command and the database-only dependency workaround for Intel macOS environments where the locked Docling/Torch package set cannot fully sync.
- Recorded the default local PostgreSQL database URL in project memory.

## Verification

- Verified local PostgreSQL connectivity with `psql -h localhost -p 5432 -U root -d postgres`.
- Ran `.venv/bin/python -m app.db.migrate` successfully from `backend/`.
- Queried `schema_migrations` and confirmed 12 applied migrations.
- Queried `information_schema.tables` and confirmed 16 public tables.
- Queried demo users and confirmed `student`, `supervisor`, `admin`, `examiner`, and `coordinator` accounts exist.

## Notes

- `uv sync` selected or resolved dependencies that require a `torch==2.12.0` wheel unavailable for this Intel macOS platform, so the full backend environment is not synced yet.
- The database migration itself only required `psycopg` and `pydantic-settings`, which were installed into the Python 3.12 virtual environment for this migration run.
