# 2026-09-22 — Main supervisor decides, co-supervisor advises

## Why

The supervision model was underspecified in the data. `student_supervisor_assignments`
was already many-to-many, so "one supervisor, many students" and "one student, many
supervisors" both worked, but nothing said which of a student's supervisors holds academic
authority. Every decision route authorized against `submissions.supervisor_id` — whichever
supervisor happened to be picked first — and a co-supervisor could see nothing at all.

Chosen model (Option A of three discussed): **the main supervisor decides, co-supervisors
read the same evidence and comment.** It matches FYP practice and needs no new decision
table.

## Changed files

### Schema
- `backend/app/db/migrations/034_supervisor_roles_and_review_comments.sql` (new)
  - `student_supervisor_assignments.role` (`main` | `co`), backfilled `main`; where a
    student carried several active rows the oldest keeps `main` and the rest become `co`,
    matching the old "oldest assignment wins" resolution.
  - `student_one_active_main_supervisor_idx`: partial unique on `student_id`
    `WHERE is_active AND role = 'main'`.
  - `review_comments` table with `author_role` frozen at write time.

### Backend
- `services/access.py` — supervisor read broadened to co-supervisors;
  `is_main_supervisor_for_submission`, `can_decide_review_queue_item`,
  `supervisor_role_for_submission` added; `can_modify_submission` narrowed to main only.
- `services/admin.py` — `role` on assignment, `_sitting_main_supervisor` guard,
  `MainSupervisorConflictError` → `409`.
- `services/submissions.py` — `_get_active_supervisor_assignment` →
  `_get_main_supervisor_id`; the main supervisor is resolved from the assignment table
  after any payload-named assignment, so naming a co-supervisor on the form cannot make
  them the decider. A supervisor named on the payload becomes main only if the student has
  none.
- `services/review/comments.py` (new) — list/create advisory comments, audit event per write.
- `services/review/queue.py` — queue list covers co-supervised items, carries `viewer_role`,
  sorts own-cases first; detail returns `comments`.
- `api/routes/review_queue.py` — decision and rubric-override now require
  `can_decide_review_queue_item` (403 with an explanatory message, not 404: the adviser can
  already see the item); `GET|POST /{id}/comments` added.
- `services/students.py` — assigned-supervisor list returns `role`, main first.
- Schemas: `admin.py`, `review.py`, `students.py`.

### Frontend
- `api/review.ts` — `viewer_role`, `ReviewComment`, `fetchReviewComments`,
  `submitReviewComment`.
- `api/students.ts`, `api/admin.ts` — `role` field.
- `components/ReviewDetailPanel.tsx` — authority derived per case
  (`canDecide && viewer_role !== 'co'`); new `ReviewCommentsSection` on the same screen as
  the evidence.
- `components/ReviewQueueList.tsx` — "Advising" badge on co-supervised rows.

### Tests
- `app/tests/test_supervision_model.py` (new, 11 tests) — one active main per student;
  auto role selection; 409 naming the sitting supervisor; submission stamped with main;
  co-supervisor reads but cannot decide / override / re-run; comments recorded as advisory
  and visible to the main supervisor; blank comment refused; unrelated supervisor gets 404.
- `app/tests/test_submissions.py` — assertion updated for the reworded 422
  ("main supervisor" rather than "assigned supervisor").

## Follow-up in the same session: the assignment update route

`GET /api/admin/student-supervisor-assignments?student_username=` and
`PATCH /api/admin/student-supervisor-assignments/{id}` (`role`, `is_active`, or both),
in `services/admin.py` (`list_assignments_for_student`, `update_assignment`,
`AssignmentRuleError`) and `api/routes/admin.py`.

The invariant being protected is the one the partial unique index states: a student with any
active assignment has exactly one active main supervisor. Three moves would break it and are
refused with `409` naming the step that works, because an admin who is only told "no" will
go around the API and do it in SQL:

- demoting the sitting main on its own → promote someone else instead;
- retiring the main while co-supervisors remain → promote one of them first;
- (retiring the *last* supervisor is allowed — refusing it would be a dead end.)

Promotion is the only move that touches two rows. The sitting main is demoted first and the
new one promoted second: the unique index is checked per statement, so the reverse order is a
constraint violation even though the end state is legal. Both rows get their own audit event.

Naming `main` in a PATCH is never refused as a conflict, unlike the create route — a PATCH
role is an unambiguous request, while the create route's role can be omitted and a default
must not move authority.

Retiring never deletes: retired rows stay listed and can be restored, because decisions
already recorded point back through them.

Frontend client: `fetchStudentSupervisorAssignments`, `updateStudentSupervisorAssignment` in
`api/admin.ts`.

Tests: 10 more in `test_supervision_model.py` — promotion demotes the incumbent; promotion
moves who decides on the *next* submission while the existing one keeps its stamp; both
refusals; retiring a co removes their access; last-supervisor retirement allowed; retire and
restore; empty PATCH → 422; non-admins → 403; unknown id → 404.

## Follow-up: the admin UI

`frontend/src/components/admin/SupervisionPanel.tsx` (new) — look up a student, see their
active and retired assignments, add a supervisor with a role, promote, retire, restore.

It **replaces** the bare "Assign a supervisor" form on `AdminPage`, which was a strict subset
of it; leaving both would have been two ways to do the same thing with different rules. That
removed `assignmentForm` / `isAssigningSupervisor` state, `handleAssignStudentSupervisor`, and
the `assignStudentToSupervisor` import from `App.tsx`, plus `AssignmentFormState` and
`initialAssignmentForm` from `types/index.ts`. `AdminPage` now takes only `session`.

Decisions in the panel:

- It tracks `loadedStudent` separately from the input box, so editing the field cannot
  silently relabel a list that still describes someone else.
- The role select defaults to **Auto**, the safe option: fills an empty main seat, otherwise
  adds an adviser. Adding someone can never displace the decider.
- The promote button reads "Promote to main (demotes current)" — it is the only action here
  that changes two rows, and hiding that would make the demotion feel like a bug.
- Restore offers "Restore as co-supervisor" when the main seat is taken, so reinstating
  someone never quietly unseats the current decider.
- API refusals are rendered verbatim. They already name the step that works, and rewording
  them would lose that.
- "No main supervisor" is stated plainly when the seat is empty: it is the reason that
  student's submissions will be refused.

## Follow-up: end-to-end cycle test

`test_full_cycle_two_submissions_main_and_co_supervisor` in `test_supervision_model.py`.
The rules above are each covered in isolation; this asserts they still hold together, in the
shape the product is actually used in:

assign main + co → student files **two** distinct theses → both stamped with the main
supervisor → both route for review → main's queue shows both as `viewer_role: main`, co's
queue shows the same item ids as `co` → co comments and is refused a decision (403) → main
reads the comment beside the evidence and records `revision_required` → student uploads a
**second version** of that submission → the student still has exactly two submissions, and
the revised one has two versions → one decision on record, by the main supervisor.

The routed count is asserted as **2, not "at least 1"**: these drafts carry unverifiable
references, so a queue with one item would mean routing had quietly stopped treating
unconfirmed sources as review-worthy, and a weaker assertion would hide that.

Two wrong assumptions were caught by running it: version upload returns **200**, not 201,
and `GET /api/students/{id}/submissions` returns `{"items": [...]}`, not `{"submissions":
[...]}`.

## Verification

- `uv run python -m app.db.migrate` — clean.
- `uv run pytest` — 279 passed (22 in `test_supervision_model.py`).
- `npm run build`, `npm run lint` — clean.
- Browser walkthrough of the admin panel against the dev servers: lookup showed the demo
  student's main supervisor; adding a second with role Auto produced a co-supervisor;
  promoting them demoted the incumbent and said so; retiring the main while an adviser
  remained rendered the 409 verbatim and left the list unchanged. Demo data restored
  afterwards — and restoring it by hand hit the partial unique index when the UPDATE ran
  before the DELETE, which is the same statement-ordering constraint `update_assignment`
  is written around.

## Notes and remaining risks

- **Not done:** the supervisor dashboard (`services/supervisors/dashboard.py`) is still
  keyed entirely on `submissions.supervisor_id`, so it counts only main-supervised work.
  That is correct as far as it goes — it is a workload view for the person answerable — but
  a supervisor has no dashboard surface for what they advise on. The review queue's
  `viewer_role` covers the immediate need.
- Decisions already recorded keep pointing at the supervisor stamped on the submission;
  the migration changes no existing submission.
