# 2026-09-22 — The Claude hallucination check runs on upload

## Why

A student uploaded a draft and then had to know that a separate button existed to have it
checked. A draft nobody checked looks exactly like a clean one from the supervisor's seat,
which is the confusion this product exists to remove.

Two decisions were taken with the user before building:

- **Background, not blocking.** The run calls the Claude CLI per unconfirmed reference and
  takes 20-30s. Blocking the upload would mean a slow or unavailable model makes the *upload*
  look broken.
- **A check that cannot run routes to supervisor review.** Same rule the pipeline already
  applies per stage: unchecked is never reported as clean.

## Changed files

- `db/migrations/035_version_verification_state.sql` — `verification_state`
  (`not_started` | `queued` | `running` | `complete` | `failed`), started/finished timestamps,
  and `verification_error`. State lives on the **version**: a run is about one draft, and a
  resubmission must not overwrite what was found in the last one. Existing rows keep
  `not_started`, which is the truth — some were checked by hand and this column cannot tell
  them apart.
- `services/auto_verification.py` (new) — `mark_queued`, `run_verification_in_background`,
  `recover_interrupted_runs`. The background task owns its own connection, never raises, and
  writes a terminal state on every path.
- `api/routes/submissions.py` — the upload schedules the run.
- `main.py` — startup marks interrupted runs `failed`. A task lives in its process; left as
  `running` the student watches a spinner that will never resolve, which is worse than being
  told it did not finish: one invites waiting, the other invites retrying.
- `core/config.py` — `auto_verify_on_upload` (default on).
- `schemas/submissions.py`, `services/submissions.py` — state exposed on the version.
- `tests/conftest.py` — off for the suite. TestClient drains background tasks inline, so
  leaving it on made **every** upload in the suite shell out to the real Claude CLI.

## The bug this surfaced

The first implementation hung the upload. Evidence from `pg_stat_activity`: the request
connection sat `idle in transaction` while the background task's own connection waited on a
`Lock` to `UPDATE submissions`.

Cause: `can_upload_version` opens a transaction, so `create_thesis_version`'s
`with connection.transaction()` is only a **savepoint** — the outer transaction stays open
holding row locks. Starlette runs background tasks **before** dependency teardown, so the
task contends with a request connection that has not committed.

Fix: commit explicitly after `mark_queued`, and issue **no further statement** on that
connection — the re-read of the submission that was there originally reopened a transaction
and reintroduced the deadlock. The response reflects the queued state in memory instead.

## Verification

- `test_auto_verification.py` (3 tests): upload runs the check unasked; a check that cannot
  run says so, leaves the upload succeeding, and routes to review; an interrupted run
  resolves to `failed` rather than a permanent spinner. The Claude CLI **and** Crossref are
  both stubbed — either one live makes the suite slow, flaky, and dependent on the host.

## Follow-up (2026-09-23): the student page shows it

- `components/student/VerificationStatus.tsx` (new) — one row per state, mounted in
  `CurrentSubmissionCard` directly under the next step and above the upload control. The
  check starts by itself, so this is the only place a student learns it is happening.
  - `not_started` is stated rather than hidden. Saying nothing is the honest-*looking*
    option and the wrong one: "no news" reads as "all clear".
  - `complete` with a `verification_error` is its own case, not folded into success - a
    partial check is not a clean bill of health.
  - The success copy says a completed check is **not an approval** and the supervisor
    decides, so the automation never reads as academic authority.
  - `aria-live="polite"`: the student pressed nothing to start this, so a screen reader user
    has no other cue that it finished.
- `pages/StudentPage.tsx` — polls every 5s **only while some version is queued or running**,
  so a settled page makes no requests. Without it the card would sit on "Checking now" until
  the student happened to reload, which is indistinguishable from a check that never
  finished. The effect deliberately does not depend on the refresh callback: the parent
  rebuilds it every render, so depending on it would tear down and recreate the interval
  before it ever fired.
- `api/submissions.ts` — `verification_state` and friends on `ThesisVersion`.

Verified against the running stack: an upload returned `queued` **immediately** (not blocked
on the 20-30s run), the card showed "Checking now", and polling alone carried it to "Check
complete" with no interaction. Console clean in a fresh tab - a `VerificationStatus is not
defined` in the older tab was stale HMR from before the import was added, the same trap as
`DataTable` earlier.

## Notes and remaining risks

- **In-process task.** No queue or worker. A restart mid-run is handled by the startup
  recovery, but there is no automatic retry — the student or supervisor re-runs it. A real
  job runner is the next step if this outgrows demo use.
- Debugging note for the future: a timed-out `pytest` leaves connections holding locks on
  `verilearn_test`, and every later run then blocks at the fixture's TRUNCATE. `pkill -f
  pytest` plus terminating the datname's backends clears it. Several runs were misread as
  product hangs before this was spotted.
