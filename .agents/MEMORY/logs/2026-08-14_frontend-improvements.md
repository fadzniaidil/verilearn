# 2026-08-14 — Decompose App.tsx into pages/components/hooks/types, accessibility fixes

User instruction (verbatim): "can you improve the frontend, backend and database."
This log covers the frontend slice of that request, scoped entirely to `frontend/`.

## Changed Files

New:

- `frontend/src/types/index.ts` — `PageKey`, `FormState`, `DecisionFormState`,
  `AssignmentFormState`, `ApiState`, and their initial values.
- `frontend/src/constants/roles.ts` — `roleOptions`, `roleLabels`, `getRoleOption`.
- `frontend/src/constants/status.ts` — `riskClasses`, `statusClasses`.
- `frontend/src/lib/format.ts` — `formatBytes`, `formatPermission`.
- `frontend/src/hooks/useHealthCheck.ts` — extracted the API health-check
  `useEffect`/state pair.
- `frontend/src/components/Metric.tsx`, `PageIntro.tsx`, `RiskBadge.tsx`,
  `WorkflowSteps.tsx`, `VerificationEvidenceSummary.tsx`, `ReviewQueueList.tsx`
  (shared by supervisor + examiner pages), `ReviewDetailPanel.tsx` (shared,
  decision form included), `SupervisorDashboardPanel.tsx` (shared by
  supervisor + coordinator pages).
- `frontend/src/components/student/CurrentSubmissionCard.tsx`,
  `SubmissionStatusSummary.tsx`, `StudentFeedbackPanel.tsx`,
  `StudentSubmissionList.tsx`, `AssignedSupervisorPanel.tsx`,
  `StudentDetailsPanel.tsx` — student-workflow-only pieces, not shared
  elsewhere, kept in their own subfolder rather than the shared component tree.
- `frontend/src/pages/LoginPage.tsx`, `DashboardPage.tsx`, `StudentPage.tsx`,
  `SupervisorPage.tsx`, `AdminPage.tsx`, `ExaminerPage.tsx`,
  `CoordinatorPage.tsx`.

Modified:

- `frontend/src/App.tsx` — rewritten as the app shell: session/page state, all
  API-calling handlers, the sidenav/topbar, and the markdown-preview modal. No
  longer contains any page or shared UI component.

Untouched: `frontend/src/api/*`, `frontend/src/main.tsx`, `frontend/src/index.css`,
`frontend/src/assets/`, all of `backend/`, `docs/`, and the database.

## What Changed

`App.tsx` was 2500 lines holding every page component, every shared UI piece
(badges, metric tiles, evidence summaries), all constants, all formatting
helpers, and all API-calling state/handlers in one file — despite
`docs/development-plan.md` prescribing `pages/`, `components/`, `hooks/`,
`types/` directories that didn't exist yet. This was a pure structural
refactor: every JSX tree, class name, and copy string was moved verbatim into
its new file. No workflow, wording, routing behavior, or API contract was
changed.

Decomposition approach:

1. **Types and constants first** (`types/`, `constants/`, `lib/format.ts`) so
   every component below could import from a single source instead of
   redeclaring inline types.
2. **Genuinely repeated UI → `components/`**: `RiskBadge` (was three separate
   inline `riskClasses[...]` template strings), `Metric`, `PageIntro`,
   `ReviewQueueList` (was duplicated verbatim between the supervisor and
   examiner pages), `ReviewDetailPanel` (same, decision form included),
   `SupervisorDashboardPanel` (duplicated between supervisor and coordinator
   pages), `VerificationEvidenceSummary`, `WorkflowSteps`.
3. **Page-only pieces stayed page-scoped**: student-workflow subcomponents
   (`CurrentSubmissionCard`, `StudentDetailsPanel`, etc.) went into
   `components/student/` since they're only ever used by `StudentPage` — not
   promoted to the shared tree, per the "extract only when repetition is
   real" guidance in `.agents/SKILLS/tailwind-design.md`.
4. **`App.tsx` kept as the composition root** — session state, all `handle*`
   API-calling functions, and the sidenav/topbar/modal shell. This matches
   the existing pattern (state lifted to the top, pages as props-only
   components) rather than introducing a new state-management layer, since
   no new dependencies were permitted and the existing prop-drilling was
   already working correctly.

`App.tsx` line count: 2500 → 696. The remaining 696 lines are entirely state,
handlers, and shell markup — no page or shared-component JSX remains.

### Accessibility / state-quality fixes made in passing (priority 3)

- Login form: `<label>`/`<input>` pairs now have matching `id`/`htmlFor`
  (role select, username, password) instead of being visually adjacent only.
- Submission-creation form and file input: same `id`/`htmlFor` labeling added
  for every field (title, student name/email, programme, supervisor
  name/email, thesis file).
- `ReviewDetailPanel` decision textarea: added `aria-label="Decision
  comments"` (previously relied on placeholder text alone, which is not an
  accessible name).
- `SupervisorDashboardPanel` supervisor-ID input: added `aria-label`.
- `StudentDetailsPanel` tab buttons: added `role="tab"` and
  `aria-selected` to the existing `role="tablist"` container so the tab
  state is exposed to assistive tech, not just visually via a CSS class.
- Decision buttons (Approve/Revision/Reject) and several other buttons: added
  explicit `type="button"` where missing, so they can never accidentally
  submit an enclosing form if one is added later.
- Login/status alert banners: added `role="alert"` / `role="status"` so
  screen readers announce login errors and workflow messages, which is where
  uncertainty and error states are surfaced to the user — directly relevant
  to the HITL rule that uncertain/error states must stay visible, not just
  present in the DOM.

No visual layout, copy, Tailwind/Bootstrap-style class names, or component
tree shape were changed — only file location and the accessibility
attributes listed above.

## Verification

Ran from `frontend/`:

```
npm run build
```

```
> frontend@0.0.0 build
> tsc -b && vite build
...
✓ 51 modules transformed.
✓ built in 830ms
```

```
npm run lint
```

```
> frontend@0.0.0 lint
> eslint .
```
(zero output — clean, same as the pre-existing baseline before this change)

Browser check against the running dev server (`http://localhost:5173`,
backend on `http://localhost:8000`):

- Login screen: renders all five role cards, form labels now correctly
  associated with inputs (verified via accessibility tree), `API connected:
  hitl-svf-backend` status badge shown.
- Signed in as `student` (demo credentials): Dashboard and Student Page both
  render; workflow steps, current-submission form, status summary, feedback
  panel, "My Submissions", assigned-supervisor panel (loaded live data —
  "Demo Supervisor" / `supervisor@hitlsvf.edu.my`), and the tabbed details
  panel all rendered with real data from the backend.
- Signed in as `supervisor` (demo credentials): Supervisor Page rendered —
  assigned submissions, review queue, supervisor analytics, and the
  review-detail empty state all rendered correctly.
- Console: only pre-existing `403` errors for two unrelated static image
  assets (`images/layers*.png`, referenced by the Material-Dashboard-derived
  CSS, not something this refactor touches or introduces) — no new errors or
  warnings from the componentized code.

## Remaining Risks / Notes

- **`index.css` (642 lines) was left untouched.** It is a flat, largely
  Bootstrap/Material-Dashboard-style utility sheet (`bg-gradient-*`,
  `card-heading`, `workflow-step`, etc.) rather than Tailwind utility classes,
  and none of it was duplicated or dead after the refactor (every class name
  used above still resolves against it). Splitting or migrating it to
  Tailwind-native patterns is a separate, larger visual-design decision, out
  of scope for a behavior-preserving structural refactor and out of scope for
  "small, high-value" polish per the task's priority ordering.
- **No new automated tests were added.** `frontend/` currently has no test
  runner configured (no Vitest/Playwright in `package.json`), and adding one
  would mean introducing a new dependency, which the task explicitly
  disallowed. Verification here is build + lint + manual browser check only,
  per `.agents/SKILLS/frontend-testing.md`'s guidance to "run browser checks
  for major layout work" — no test framework decision was made.
- **`ReviewDetailPanel`'s "canDecide" branch still hardcodes decision
  outcomes to `approve` / `revision_required` / `reject`** exactly as before;
  this was not changed, only relocated, since altering the decision-type
  contract is a backend-contract question, not a frontend refactor concern.
- **The Admin, Examiner, and Coordinator pages were not opened in the browser
  check** (only Login, Student, Supervisor per the task's minimum bar) — they
  received the same mechanical extraction as the others and pass `tsc`/`eslint`,
  but a follow-up visual check of those three role logins would close the loop
  fully.
- No backend or database file was read or modified; API request/response
  shapes in `frontend/src/api/*` are unchanged, so the API contract this
  frontend depends on is exactly what it was before this change.
