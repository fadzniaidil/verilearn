# 2026-08-14 — Add ARCHITECTURE.md and refresh agent instruction files

Sources: the repository as built, plus `docs/WhatsApp Image 2026-05-02 at 9.08.35 PM (1).jpeg`.

## Changed Files

- `ARCHITECTURE.md` (new)
- `CLAUDE.md`
- `AGENTS.md`

## What Changed

### ARCHITECTURE.md (new)

An as-built system map, distinct in purpose from the plan docs: the plans say what is
intended, this says what exists. Contents:

- Framework title, purpose, and the hallucination-vs-inattention distinction.
- System shape: frontend to `/api` to FastAPI to raw SQL to PostgreSQL, with the external
  academic sources and which are key-gated.
- Layer map for all seven diagram layers, each pointing at real files, routes, and tables,
  with per-module status (2.2 claim analysis marked deferred, 2.1 marked partial).
- Crawler source table with implementation status and env-var gate per source, plus the
  non-negotiable crawler rules (no Sci-Hub, no Scholar scraping, key-missing degrades one
  source only, always record `source_db`).
- Rubric/routing bands, the `0.82` confidence threshold, and the 409-vs-404 distinction.
- Storage layer mapping each diagram data store to its real tables, including the
  `document_references` / `crossref_lookup_cache` naming divergence.
- Data flow key, frontend structure, cross-cutting rules, commands, and known gaps.

### CLAUDE.md

- Points to `ARCHITECTURE.md` first, with a table describing what each doc answers.
- Repository shape now lists real subdirectories and states the repo is past scaffolding.
- Replaced the aspirational route list with the implemented API inventory grouped by area,
  plus a warning not to change response shapes the frontend consumes.
- Noted the two table-name divergences under shared vocabulary.
- Added the rule to update `ARCHITECTURE.md` in the same change as any structural addition.

### AGENTS.md

- Added the full framework title, the diagram reference, and the two-failure-mode rule.
- Split "source of truth" into intent (`docs/project-plan.md`) and current reality
  (`ARCHITECTURE.md`).
- Removed the now-false "repo is currently early-stage scaffolding" line, which would have
  misdirected future work toward greenfield choices.
- Named layer 2's crawler module and layer 3 as AI pre-scoring.
- Expanded the API list with the routes that exist but were missing (auth, admin,
  verify-references, score, crawler).
- Added engineering rules for connector key-gating, source recording, banned sources, and
  migration immutability.

## Verification

Every specific claim in ARCHITECTURE.md was checked against the code, not assumed:

- Route inventory read from `backend/app/api/routes/*.py` decorators and router prefixes.
- Table list from `psql \dt` against the live database — 16 tables plus `schema_migrations`.
- `HIGH_CONFIDENCE_THRESHOLD = 0.82` at `routing.py:15`.
- The 409 path confirmed at `submissions.py:139-141`.
- 16 migration files present; `run_migrations()` called once from the app lifespan.
- `index.css` is 642 lines.
- Frontend page/component inventory from the `frontend/src/` directory listing.

## Notes / Risks

- ARCHITECTURE.md will drift as code changes. Both `CLAUDE.md` and `AGENTS.md` now carry an
  explicit rule to update it in the same change that adds a route, table, service, or page.
- The document records the plan-vs-schema naming divergence rather than hiding it, so SQL
  written from the docs does not fail against the real tables.
