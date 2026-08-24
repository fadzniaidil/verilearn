# 2026-08-24 — Student submission ledger, cycle status flow, and modal submission

## Goal

Give the student workspace a table of every thesis they have submitted (not just one),
show each one's position in the AI Learning Cycle, record how many revisions and
supervisor review rounds it has taken, and move submission creation into a modal so the
ledger owns the page. The same revision figures had to be visible to the supervisor.

## Approach

No schema change. Everything the flow needs already exists:

- stage ← `submissions.status` (`draft`, `uploaded`, `analyzing`, `review_required`,
  `revision_required`, `approved`, `rejected`)
- revisions ← `thesis_versions` count minus the original
- review rounds ← `student_feedback` rows for that submission

Deriving keeps a single source of truth. A stored `stage`/`revision_count` column would be
a second copy that can drift from the records the audit trail is built on.

## Changed files

New:

- `frontend/src/lib/submissionFlow.ts` — flow derivation: stage, rail position, revision
  and review counts, next action, and a merged student/supervisor timeline. Also the date
  and tone-class helpers the new components share.
- `frontend/src/components/Modal.tsx` — the app's dialog shell (Esc, backdrop close, focus
  in on open and back to the trigger on close, body scroll lock).
- `frontend/src/components/FlowRail.tsx` — four-segment cycle rail, shared by the student
  table and the supervisor's assigned list. Stage name is always printed; colour never
  carries the state alone.
- `frontend/src/components/student/SubmissionsTable.tsx` — one row per thesis: title,
  stage rail, `v3 / 2 revisions / 1 review`, last activity, "Your move" vs "Waiting on
  supervisor", next step.
- `frontend/src/components/student/SubmissionTimeline.tsx` — revision history, uploads and
  supervisor decisions interleaved in the order they happened.
- `frontend/src/components/student/NewSubmissionModal.tsx` — the create form, prefilled
  from the student's supervisor assignment.

Changed:

- `frontend/src/pages/StudentPage.tsx` — rebuilt around the ledger: stat tiles, table,
  then a detail region for the selected submission (four-step rail, action card, status
  summary, feedback, timeline, details panel).
- `frontend/src/components/student/CurrentSubmissionCard.tsx` — rewritten in Tailwind; the
  create form moved to the modal, so it is now purely the action surface for one
  submission and names the next version number explicitly.
- `frontend/src/pages/SupervisorPage.tsx` — assigned submissions now show `v3 · 2
  revisions` and the same rail instead of a bare status string.
- `frontend/src/App.tsx` — `handleCreateSubmission` returns a boolean so the modal closes
  only on success; `handleLoadFeedback` takes a student id and an `announce` flag and is
  called once at student sign-in so review-round counts populate without a click.

Removed:

- `frontend/src/components/student/StudentSubmissionList.tsx` — superseded by the table.

## Bug found and fixed

`handleLoadStudentSubmissions`, `handleLoadFeedback`, and `handleLoadSupervisorSubmissions`
all take an optional id as their first parameter but were passed directly as `onClick`
handlers, so React handed them the click event as the student/supervisor id. Every
"Refresh" button failed with "Student not found" — pre-existing, confirmed live in the
browser. Now wrapped as `() => void handler()` at the call sites in `App.tsx`.

## Verification

- `npm run build` and `npm run lint` clean.
- Driven live at `http://localhost:5173/student`: created a submission through the modal,
  uploaded three versions through the API, confirmed the table reported `v3 / 2 revisions
  / 0 supervisor reviews` with the `SUBMITTED` rail, the stepper read "Revision — 2 MADE",
  the timeline listed all three uploads in order, and Refresh updated in place after the
  fix. Signed in as the supervisor and confirmed "Demo Student · v3 · 2 revisions".

## Notes and remaining risks

- The review-round column depends on `GET /api/students/{id}/feedback` having been loaded.
  It is fetched at sign-in; if that call fails the count reads 0 rather than erroring.
- The supervisor's rail cannot show review rounds — feedback is a per-student query and
  the supervisor screen does not load it. A per-submission feedback count on the
  supervisor submissions payload would close that gap.
- Verification left one demo submission with three versions in the local dev database.
