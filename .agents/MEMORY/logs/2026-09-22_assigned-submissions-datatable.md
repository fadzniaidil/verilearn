# 2026-09-22 — Assigned submissions becomes a data table

## Why

"Assigned submissions" was an unbounded `<ul>` in the supervisor's narrow left column. One
supervisor carries many students and each student many submissions, so the list grows with
the teaching load and had no search, no paging, and no ordering — a supervisor with thirty
students could only scroll.

## Layout decision

The table was **moved out of the 4/12 left column to full width above the split**. A table
with a search box, a page-size control and five columns needs roughly 48rem; the column it
lived in renders at ~233px. Keeping it in place would have satisfied the request literally
and produced something unusable. The split below keeps its original job — what needs
attention (the review queue) beside the evidence for whatever is open.

## Changed files

- `frontend/src/components/DataTable.tsx` (new) — generic sortable, searchable, paginated
  table. Written reusable because the workspace has several lists with the same problem
  (review queue, decision history).
  - Filtering and sorting run in the browser over rows already loaded. These lists are
    per-supervisor and bounded by a real teaching load, so paging the API would add a round
    trip per keystroke for nothing. Noted in the file as the seam to move server-side.
  - A column without a `value` is excluded from search and sort — that is what keeps the
    action column from being sortable.
  - Missing values sort last in **both** directions: "unknown" is not "lowest".
  - `[...filtered].sort(...)` — the caller's array is never reordered in place.
  - The page number is clamped during render, not in an effect, so narrowing a search while
    on page 4 cannot paint an empty table for a frame and read as "no results".
  - Header count shows "8 of 31 rows" when filtered, so a search hiding rows is visible.
  - `aria-sort` per header, `scope="col"`, labelled search and page-size controls.
  - "Nothing here" and "nothing matched" are separate messages.
- `frontend/src/pages/SupervisorPage.tsx` — `SupervisorSubmissionList` rewritten over
  `DataTable`: Thesis (+ programme), Student, Stage in cycle (the existing `FlowRail`),
  Versions, Evidence actions. Stage sorts and searches on the **label a supervisor can see**,
  not the raw status, so typing what is on screen finds it.

## Verification

- `npm run build`, `npm run lint`, `tsc --noEmit` — clean.
- Browser, signed in as Demo Supervisor with two submissions: table renders with search,
  page-size and Refresh; typing "workload" narrowed to 1 row with the caption reading
  "1 of 2 rows" and the footer "1–1 OF 1"; clicking Versions twice sorted descending (v4
  above v2) with the ↓ indicator on the active column.
- Console clean in a **fresh tab**. An earlier `DataTable is not defined` in the old tab was
  stale HMR from before the import was added — the tab's console buffer does not clear on
  navigation, which is worth remembering when reading it.

## Follow-up: the review queue too

`components/ReviewQueueList.tsx` rewritten over `DataTable`, and both screens that use it
restructured the same way — table full width on top, the open case's evidence beneath.

- Columns: Thesis (+ student, + the "Advising" badge a co-supervisor needs before opening a
  case), Risk (+ "Prioritised"), Score with confidence under it, Why it was routed, Status.
- **Risk sorts by band, not alphabetically.** By name it would read high, low, medium.
- Confidence sits under the score because the two are read together: a high score at low
  confidence is not an approval.
- New `openItemId` prop highlights the row whose evidence is showing, so a reviewer can tell
  which case the panel below belongs to. Passed from `reviewDetail?.item.id` on both pages.
- The API's ordering (own cases before advised, high priority first, oldest first) is still
  the default; sorting is offered on top of it, not instead of it.
- On the supervisor screen the queue leads and assigned submissions follows: the queue is the
  work waiting on this person, the roster is what they browse. The open case now gets the
  full width, which is more room than the old 8/12 column.

Verified in the browser on both the supervisor and examiner screens: table renders, clicking
a row opens that case below (Workload thesis: 7/20, high, 18% confidence, priority high),
console clean in a fresh tab.

## Notes

- One lint error was hit and fixed properly rather than suppressed: resetting the page inside
  a `useEffect` tripped `react-hooks/set-state-in-effect`. The reset belongs on the search
  and page-size change handlers, which also keeps the table a pure function of its state.
- The demo queue shows the same thesis four times. That is pre-existing: each scoring run
  creates a new risk assessment and therefore a new queue item, and this database has had
  several test runs. Not introduced by the table, but the table makes it obvious - worth
  deciding whether a superseded queue item for the same version should be closed.
