# 2026-09-17 — P0 remediation from the improvement plan

All four blocking items in `docs/improvement/01-remediation-plan.md` are done.
Backend suite: **186 passed** (was 148).

## P0.1 — Authorization across every data route

Previously one route of ~34 validated the session.

**New:** `backend/app/services/access.py` — the single place the resource rules
live (`can_view_submission`, `can_modify_submission`, `can_upload_version`,
`can_view_student`, `can_view_supervisor`, `can_review_queue_item`,
`DECISION_ROLES`). Denials are `404` where an id is guessable, so a probe cannot
confirm a record exists.

**Changed routers:** `submissions.py` (13 routes), `review_queue.py`,
`students.py`, `supervisors.py`, `navigation.py`, `crawler.py`, and the one
unguarded route in `admin.py` — `POST /student-supervisor-assignments`, found
during this work. It decides who may read a student's thesis, so it was the
hinge every other rule turns on.

**Identity now comes from the session, not the body:**
`create_submission(..., student_id=...)` and
`create_expert_decision(..., supervisor_id=...)`. Both keep the parameter
optional so the services can still be driven directly.

**Also:** `list_review_queue(..., supervisor_id=...)` scopes the queue to the
signed-in supervisor; `services/auth.py` gained `hash_password`, which the
application previously had no way to produce (the demo hashes came from
migration 008).

## P0.2 — All four upload formats now analyse

`docx_parser.py` split into `parse_paragraphs` (format-agnostic) plus
`parse_docx` and a new `parse_markdown`. `parsing/documents.py` routes non-DOCX
through the Markdown review copy the upload already produces. A failed
conversion (PDF without Docling) records `markdown_conversion_unavailable`
rather than silently producing an empty parse.

Verified on the review's own test thesis: the Markdown path extracts the same
5 citations and 5 references as the DOCX path.

## P0.3 — Scoring is idempotent and scoped to the current version

`_latest_parsed_document` → `_current_parsed_document`, scoped to
`submissions.current_version_id`; raises the new `CurrentVersionNotAnalyzedError`
(HTTP 409) instead of silently scoring a replaced version.
`_insert_review_queue_item` → `_upsert_review_queue_item`: one open queue item
per thesis version, re-pointed at the newer assessment; a decided item is left
alone. Fixed in `scoring/routing.py`, so `POST /verify` inherits it.

## P0.4 — Feedback reports the right verification row

`feedback/student.py` now selects the Crossref row and the AI row separately
(`AND rv.source = ...`, plus an `id` tiebreak for the identical transaction
timestamps) and gives the student distinct wording per AI verdict. An unrun
check says it did not run.

## Tests

- `app/tests/test_route_authorization.py` (new) — anonymous / wrong principal /
  right principal for every data route.
- `app/tests/test_feedback_sources.py` (new) — DB-backed, writes both
  verification rows with an identical timestamp and asserts the same result in
  either physical row order. Confirmed to fail when the source filter is removed.
- `test_submissions.py` — sessions added to the fixture; two format tests
  replaced to match the new contract; two scoring tests added.

## Verification

- `uv run pytest` → 186 passed.
- Live: every line of the review's anonymous probe table now returns 401.
  Student and supervisor sign-in, student workspace, supervisor queue and
  dashboard all verified in the browser with no console errors.

## Notes and remaining risk

- Review Finding 9 was **overstated and is withdrawn**: `_record_failure`
  already logs the full traceback via `logger.exception`. Corrected in
  `docs/review/02-findings.md`.
- `ARCHITECTURE.md` "26 live tables" corrected to 22.
- The dev `verilearn` database still holds the review's test submission and the
  3 duplicate queue items created by the pre-fix probes. Left in place rather
  than deleted; clear it before using the database for anything else.
- Auth remains an MVP surface: no registration, password reset, session
  revocation, or rate limiting. Route authorization is fixed; the identity layer
  under it is not.
- P1–P3 of the improvement plan are untouched.
