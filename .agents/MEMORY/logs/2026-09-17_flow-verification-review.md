# 2026-09-17 — End-to-end flow verification review

## Scope

Live verification of the six-stage AI Learning Cycle against the running stack
and the local `verilearn` database. No application code changed; this is a
review, written to `docs/review/`.

## Changed files

- `docs/review/README.md` (new) — index and verdict
- `docs/review/01-flow-verification.md` (new) — stage-by-stage trace
- `docs/review/02-findings.md` (new) — 10 ranked findings with reproductions
- `docs/review/03-method.md` (new) — how to repeat the run

## Result

The cycle works end to end: upload → parse → Crossref → AI fabrication check →
claim analysis → score 7/20 → high-risk routing → supervisor decision →
feedback → resubmission as a new version, with all prior analyses preserved.
Backend suite: 148 passed.

The core discrimination claim held on a purpose-built draft: a real paper
Crossref could not resolve came back `likely_genuine`, an invented reference
came back `likely_fabricated`, and two unindexed-but-plausible entries came back
`indeterminate`.

## Findings raised (detail in docs/review/02-findings.md)

High: (1) only 1 of ~34 routes validates the session, including unauthenticated
writes; (2) upload accepts 4 formats but only DOCX parses; (3) `POST /score` is
not idempotent and duplicates review queue items; (4) student feedback selects
the latest verification row without filtering `source`, and Crossref/AI rows
share an identical transaction timestamp, so the row shown is non-deterministic
— and AI verdicts never reach the student.

Medium: (5) `/verify` returns a pre-verification snapshot; (6) pipeline audit
events have a NULL actor; (7) scoring targets the latest parsed document rather
than the current version; (8) verification is a ~31s synchronous request.

Low: (9) claim-analysis errors flattened to a class name; (10) StrictMode
duplicate requests in dev.

## Verification performed

Live API calls against `:8000`, direct SQL against `verilearn`, the browser at
`:5173`, and `uv run pytest`. Every finding in the document has a reproduction.

## Remaining risks / notes

- The unauthenticated probes mutated the test submission (extra risk
  assessments and queue items). The test data is still in the local database
  and should be cleared before other use.
- Only student and supervisor roles were exercised; admin, examiner and
  coordinator paths, the crawler routes, and PDF conversion were not.
- Finding 4 is the one most worth fixing next: it is a two-line divergence from
  a pattern the codebase already gets right in `scoring/routing.py`.
