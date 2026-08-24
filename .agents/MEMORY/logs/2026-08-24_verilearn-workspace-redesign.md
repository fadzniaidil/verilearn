# 2026-08-24 — Login and role workspace redesign

Branch: `design/verilearn-workspace-redesign`.

> This work was done once before in an earlier session and lost: it was never
> committed, and the `fix/markdown-paper-dedup` merge ran in the same working
> tree and discarded the uncommitted changes. Rebuilt and committed straight
> away this time. If two sessions share this worktree, commit before handing
> off.

## Diagnosis

The login screen and the five role screens shared structural problems, not
colour problems:

1. The login had a role `<select>` *and* a separate list of role cards — two
   controls for one decision.
2. Every workspace page opened with the same full-width hero card repeating one
   sentence about role scoping: ~120px of identical chrome on five screens.
3. The dashboard was undecidable — four tiles reading `None / Not run / None /
   0`, a permission chip wall, two lines of prose. Nothing to act on.
4. Permission chips (`SUBMISSION_CREATE`) put system vocabulary on the screen
   people open to get work done.
5. Empty states were dead ends: "No submissions have been assigned to you yet."
6. The supervisor analytics panel asked the signed-in supervisor to type their
   own Supervisor ID, which the system already knew.

## Login

- Two columns, not three. The `<select>` is gone; the role tiles are the input
  (real radios, native keyboard nav, `:focus-visible` ring on `--signal`).
- Signature element: the six-stage cycle as a monospaced ledger with a drawn
  return hook from 06 back to 01. Numbering is earned — the stages are an
  ordered loop, and a revision is a new version, never an overwrite.
- API status became a stamped record footer: status dot **plus** a text label.

## Shared layer (new)

- `components/PageHeader.tsx` — replaces `PageIntro` and the dashboard hero.
- `components/EmptyState.tsx` — says what the state means and what to do, or
  who acts next when the reader cannot.
- `components/StatTile.tsx` — replaces `Metric`; adds `hint` and a quiet
  `empty` treatment so a row of zeroes stops reading as a row of problems.
- `components/WorkflowSteps.tsx` — rewritten as the cycle rail: the login's
  static ledger, now live state. Every step carries its own word.

`PageIntro.tsx` and `Metric.tsx` were deleted; all consumers migrated.

## Per screen

- **Dashboard** — the cycle rail plus one derived "next move" panel, with a
  button into the role's own workspace (new `workspaceItem` lookup in `App.tsx`).
  Permission chips moved into a collapsed `<details>`.
- **Supervisor** — analytics moved below the review flow instead of crowding
  the queue column; real empty states; header carries waiting/high-risk counts.
- **Supervisor analytics** — takes a `mode`: `self` loads the signed-in
  supervisor's record with no identifier field, `lookup` keeps the input for
  coordinators. `handleLoadDashboard` falls back to `session.user.id`. Stacked
  `<p>` output became aligned `<dl>` breakdowns.
- **Coordinator** — risk spread as stat tiles above the supervisor lookup.
- **Examiner** — `PageHeader` with routed count; the review-detail placeholder
  became an `EmptyState`.
- **Admin** — "Assign a supervisor" now leads the screen; it gates the whole
  cycle. Role matrix reads as a `<dl>`; own permissions collapsed.
- **Research papers** — 132 entries went from a card gallery with 132 identical
  "Open paper" buttons to a dense list where the row is the control.

## Two systemic fixes

- **CSS layering.** `index.css` declared `h1`–`h6`, `p` and `a` unlayered, so
  those element rules outranked every Tailwind utility — a `text-lg` on an
  `<h2>` silently did nothing and card headings rendered at 1.8rem regardless.
  Wrapped in `@layer base`, which sits below `utilities` in Tailwind's order.
  This is why heading sizes across the app corrected in one step.
- **Mobile sidebar.** Below 900px the sidebar laid out as a wrapping flex row
  above the content, putting brand, role label, nav list and collapse button on
  one line where none aligned. It is now an off-canvas drawer with a scrim.
  `App.tsx` seeds the state from the load-time width **and** reconciles it on
  mount and on `resize`, because the initial value is only correct for the width
  the app happened to load at.
- Collapsed nav buttons gained `aria-label` and `aria-current`; icon-only
  controls previously had no accessible name.

## Verification

- `npm run lint` clean; `npm run build` succeeds.
- Login and student workspace rendered at 1440x960 and 1280x900.
- 375x812: `scrollWidth === clientWidth`; drawer confirmed collapsed after a
  reload at that width.
- The sidebar reconcile handler was verified by dispatching a `resize` event at
  1440px: `collapsed` went `true → false`. Note the automation browser pane
  resizes via CDP device metrics and emits neither `resize` nor a `matchMedia`
  `change` event, so viewport-crossing behaviour could not be observed by
  resizing the pane — only by dispatching the event.

## Notes and remaining risks

- Dead `.role-card` / `.role-stack` CSS removed; `.role-mark*` and
  `.role-accent-*` are still in use.
- `handleLoadDashboard` prefers `session.user.id` for supervisors. A supervisor
  wanting to inspect a different supervisor would need the coordinator's lookup
  mode; no such requirement exists today.
- The drawer button keeps the label "Collapse menu" on mobile for consistency
  with desktop, though on a small screen the action reads more like "close".
