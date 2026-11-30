# Three-thesis pilot cycle — 2026-10-25

## Changed files and records

- Added ignored, private `NALI-thesis/make-pilot-cycle-revisions.py` and three reflection-only version-2 artifacts under `NALI-thesis/pilot-cycle-revisions/`.
- Added ignored pilot state and report files: `NALI-thesis/pilot-cycle-2026-10-25.json` and `NALI-thesis/pilot-cycle-2026-10-25.md`. Updated the ignored `make-pilot-report.py` and regenerated `pilot-run-2026-10-25.md` to show version and simulated-decision counts.
- Used the pilot supervisor account to record three explicitly test-only `revision_required` decisions on A22MJ5012, A22MJ4005, and A22MJ3005 version 1. Each created student feedback and audit records.
- Used the matching pilot student accounts to upload version 2. Parsed and Crossref-checked each new version, ran deterministic claim alignment, and scored/routed each to a new pending supervisor review item.

## Verification

- Authenticated supervisor review detail returned HTTP 200 for all three original queue items. Authenticated student feedback returned the corresponding decision for each account.
- All three version-2 uploads returned a new version record and were parsed. Crossref counts were 25, 24, and 63; scores were 4/high, 4/high, and 10/medium, all routed to human review.
- Authenticated student and supervisor APIs confirmed two versions, retained version-1 feedback, `feedback_delivered_between=true`, and a new pending version-2 queue item for each case.
- Original version-1 uploads matched the source-file SHA-256 hashes. Version-2 artifacts contained the simulated-reflection marker.

## Remaining risks and notes

- The reflection-only versions did not make academic corrections. The version comparison's persisting flags are expected test data, not a student-inattention verdict.
- Optional model plausibility was not rerun on version 2. The version-level automatic verification state remains `not_started`; manual Crossref, deterministic claim analysis, scoring, and routing records exist separately. A human supervisor must make any substantive academic decision.
