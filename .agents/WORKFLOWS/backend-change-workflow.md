# Backend Change Workflow

## Adding or changing a route

1. Schema first: request/response models in `app/schemas/`.
2. Business logic in the owning `app/services/` module - never in the route handler.
3. Route in `app/api/routes/`, mounted under `/api`.
4. Authorization: validate the signed session and scope the resource to the authenticated
   principal. Do not copy older routes that only filter by path IDs.
5. Add tests in `backend/app/tests/`.
6. Update the route table in `ARCHITECTURE.md` and `CLAUDE.md`.

Do not change an existing request/response shape without saying so explicitly - `frontend/src/api/`
consumes them.

## Database change

1. New file in `backend/app/db/migrations/`, next sequential number. Never edit an applied
   migration - it is immutable.
2. Parameterized raw SQL only. No ORM, no string-concatenated queries.
3. Use real table names (`document_references`, `crossref_lookup_cache`).
4. Preserve history: new rows for new versions and evaluations, never destructive updates to
   prior analysis records.
5. Apply with `uv run python -m app.db.migrate`, then run the suite.
6. Update `docs/database-plan.md` and the table list in `ARCHITECTURE.md`.

## External source or AI provider change

1. Gate it on configuration; a missing key disables that source only.
2. Record `source_db` provenance on every crawled record.
3. Never send full thesis text externally. Never integrate an access-bypass source.
4. Cache the lookup and make failures review-worthy rather than silently absent.
