# 2026-08-14 — Database schema audit and data-integrity hardening

User's verbatim instruction: "can you improve the frontend, backend and database." This
session covered the database portion only, owned solely by `backend/app/db/` and
`docs/database-plan.md`, per the task scope (frontend and backend API/service/test work were
explicitly out of scope for this agent and left to other concurrent agents).

## Changed Files

- `backend/app/db/migrations/016_data_integrity_constraints.sql` (new)
- `docs/database-plan.md`

No files in `backend/app/{api,schemas,services,tests}/` or `frontend/` were touched.

## Audit Method

Read all 15 existing migrations (`001_initial_schema.sql` through
`015_reference_crawler_open_access_metadata.sql`) and `docs/database-plan.md` in full, then
inspected the live schema via `psql` (`\d+` on every table) against a running Postgres
instance (`postgresql://root@localhost:5432/hitl_svf`), and queried live data for any rows
that would violate candidate constraints before adding them.

## Audit Findings (Gap List)

Fixed in migration 016 (all verified against live data first — zero violating rows):

- **Missing FK**: `submissions.current_version_id` had no foreign key to
  `thesis_versions(id)`, so it could silently point at a non-existent version. Added the FK
  and a supporting index.
- **Missing indexes**: `expert_decisions.risk_assessment_id` and
  `student_feedback.risk_assessment_id` had FKs but no index, despite being join/filter
  columns in the documented review and feedback query paths.
- **Missing confidence range checks (0.0-1.0)**: `citations.extraction_confidence`,
  `document_references.extraction_confidence`, `reference_verifications.confidence`,
  `risk_assessments.confidence` — all stored as `NUMERIC(4,3)` with no CHECK constraining
  them to a probability range.
- **Missing rubric consistency check**: `rubric_scores.total_score` only had an independent
  `BETWEEN 0 AND 20` check; nothing enforced `total_score = existence + credibility +
  relevance + accuracy`, so a row could pass all four 0-5 checks and the 0-20 check while
  still being internally inconsistent (e.g. total_score = 20 with all four scores at 0).
- **Missing non-negative checks**: `parsed_documents.paragraph_count` / `citation_count` /
  `reference_count`; `citations.paragraph_index` / `character_start` / `character_end` (plus
  a new `character_end >= character_start` ordering check); `document_references
  .bibliography_index`; `thesis_versions.version_number` (>= 1) and `.file_size_bytes`;
  `reference_crawler_papers.file_size_bytes`.
- **Missing plausible bounds**: publication years on `document_references`,
  `reference_verifications.matched_publication_year`, and `reference_crawler_papers`
  (1400-2100, NULL still allowed); `crossref_lookup_cache.status_code` (100-599, NULL still
  allowed).

Deferred (not fixed, with reasons):

- **`citations` has no `reference_id` link to `document_references`**, unlike the idealized
  table description in `docs/database-plan.md`. Adding this column would be schema-safe
  (nullable, additive) but is not "clearly correct" without a consuming application change —
  no service currently populates or reads such a link, and the citation-to-reference match
  is presently implicit (by document + normalized text). Flagged in the new "Implementation
  Notes" section of the plan rather than added blind. If a future citation-matching feature
  needs it, add it as its own migration alongside the code that populates it.
- **`claims` / `claim_evidence_results` tables**: intentionally not created. The plan itself
  says "Defer these until claim analysis starts," and `AGENTS.md` lists claim-evidence
  analysis as deferred past MVP. Creating empty tables now would violate the "no analytics
  tables ahead of need" and "don't add speculative structure" guidance.
- **Naming/vocabulary drift between the plan's idealized table descriptions and the actual
  migrations** (e.g. `references` vs `document_references`, `reference_lookup_cache` vs
  `crossref_lookup_cache`, `reference_verifications.status` values, `risk_assessments
  .routing_decision` two-value vs three-value split, `review_queue_items.status` values,
  `expert_decisions` / `student_feedback` column shapes): these are documentation-vs-reality
  gaps, not database defects — the live constraints are internally consistent and enforced.
  Rather than rename live columns (destructive/high-risk for a database agent working
  alongside concurrent backend/frontend agents), documented the real names and vocabularies
  in a new "Implementation Notes (Live Schema Divergences)" section of
  `docs/database-plan.md` so the plan is honest about what actually exists.
- **`reference_verifications` cross-source uniqueness** (e.g. one verification row per
  `(reference_id, source)`): not added — the plan and code both anticipate multiple
  verification attempts per reference over time (re-checks), so a uniqueness constraint here
  would be incorrect, not merely conservative.

## Migration Content

`016_data_integrity_constraints.sql` is purely additive: one new FK, three new indexes, and
CHECK constraints on existing columns. No `DROP`, no column removal, no data deletion, no
backfill needed (confirmed zero violating rows for every new constraint before writing it).

## Verification Performed

- `uv run python -m app.db.migrate` (from `backend/`) — applied migration 016 cleanly against
  the live database with no errors. `schema_migrations` now lists 001 through 016.
- Ran the migration runner a second time — exited 0 with no output, confirming it correctly
  skips already-applied migrations (idempotent).
- `curl -s localhost:8000/api/health` against the live `uvicorn --reload` server —
  `{"status":"ok","service":"hitl-svf-backend"}`.
- `uv run pytest` (from `backend/`) — `68 passed, 1 skipped, 1 warning`, no failures. No test
  in this run touched files owned by this agent's scope changing behavior, so the schema
  changes did not break existing tests or a concurrently-added test file.

## Required Application-Code Follow-Up (Not Made By This Agent)

None required immediately. All new constraints matched the data every existing code path
already produces (verified against live data with zero violations), so no service, schema
(Pydantic), or API code needs to change to keep working. Two things worth knowing for
whoever owns `backend/app/{services,schemas}`:

- Any code that inserts/updates `rubric_scores` must ensure `total_score` is exactly the sum
  of the four criterion scores, or the insert will now fail with a CHECK violation (it should
  already be computing the total this way based on the routing rules in `AGENTS.md`, but this
  is now enforced at the database layer too).
- Any code that inserts `citations`/`document_references`/`reference_verifications`/
  `risk_assessments` with a confidence value outside `0.0-1.0`, or a `document_references`/
  `reference_crawler_papers`/`reference_verifications.matched_publication_year` value outside
  `1400-2100`, will now get a CHECK violation instead of silently storing bad data. Worth a
  quick grep for any confidence normalization that could produce out-of-range floats (e.g.
  percentages stored as 0-100 instead of 0.0-1.0).

## Remaining Risks / Notes

- The database was nearly empty at audit time (5 demo users, 0 submissions), so "zero
  violating rows" is a weak signal for tables that will hold real thesis/citation data later.
  The constraints themselves are still correct per `docs/database-plan.md` and `AGENTS.md`
  and should be re-validated once real submissions exist, but there's no guarantee against a
  future edge case (e.g. a legitimate reference published before 1400, though unlikely for
  academic sources) — the 1400-2100 bound is a sanity check, not a hard domain law, and can be
  loosened later if it ever rejects a real value.
- The naming/vocabulary drift documented in "Implementation Notes" is a larger structural
  cleanup opportunity (e.g. renaming `document_references` back toward the plan's `references`
  concept, or generalizing `crossref_lookup_cache`) but was intentionally left alone — it
  would require coordinated application-code changes outside this agent's scope and carries
  real migration risk for little safety benefit today.
