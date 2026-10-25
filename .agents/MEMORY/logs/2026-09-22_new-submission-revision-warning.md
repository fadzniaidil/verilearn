# 2026-09-22 — Warn before a revision is filed as a new submission

## Why

A student can create unlimited submissions — nothing restricts it at any layer
(`submissions.student_id` carries a plain btree index, `create_submission` has no guard,
and the "New submission" button is always enabled). That is correct: a student may
genuinely have more than one thesis.

The risk is the confusion next to it. A revision belongs under its own submission as a new
version; filing it as a new submission starts a separate record with no link to the earlier
analysis, feedback, or decisions, and puts a fresh item in the supervisor's queue as if it
were unrelated work.

A browser walkthrough showed the flow already steers well once a submission is selected —
the card reads "Upload version 5", the copy says earlier versions are kept, and the ledger
separates "Submissions: 1" from "Revisions submitted: 3". The residual gap was only that
"New submission" appears twice in the header with equal weight and the modal said nothing
about work already in progress.

## Changed files

- `frontend/src/components/student/NewSubmissionModal.tsx` — optional
  `openSubmissionTitles` prop. When non-empty, the form leads with a note naming the open
  thesis and pointing at the version path. It warns; it does not block, because multiple
  theses are legitimate.
- `frontend/src/pages/StudentPage.tsx` — `openFlows` extracted from the existing
  `flows.filter((flow) => flow.isOpen)` that already fed the "Still in the cycle" tile, and
  its titles passed to the modal. No new data fetching.

The titles are named rather than counted: a student will not connect "you have 1 open
submission" to the revision they came here to file.

## Verification

- `npm run build`, `npm run lint`, `tsc --noEmit` — clean.
- Browser, both branches: with the demo submission at `review_required` the modal showed
  "You already have an open submission: Detecting Fabricated Citations in AI-Assisted
  Academic Writing…"; with it flipped to `approved` the note was absent. Demo status
  restored to `review_required` afterwards.

## Notes

- Backend untouched — no test run needed, and none of the 278 backend tests cover this.
- Not done: no frontend test covers the branch. The repo has no component test harness, so
  adding one would be a larger decision than this change warrants.
- The two "New submission" buttons were deliberately left enabled. The student page is a
  ledger of multiple theses by design — its empty state says "Select a submission to work
  on it" — so gating the button would fight the screen's own premise.
