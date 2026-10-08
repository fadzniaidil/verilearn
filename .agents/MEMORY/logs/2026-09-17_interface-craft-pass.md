# 2026-09-17 — Interface craft pass (fluid-interface principles)

## Scope

Visual and interaction refinement of the existing "Verification Ledger" design
system. No component markup, route, schema, or API shape changed — the work is
entirely in `frontend/src/index.css`.

## Changed files

- `frontend/src/index.css`

## What changed

1. **Motion tokens.** Added `--ease-snap` (settles without overshoot),
   `--dur-press` (90ms) and `--dur-settle` (260ms) alongside the existing
   `--ease`/`--dur`. Press feedback is deliberately faster than state changes.
2. **Press feedback.** Buttons, nav links, queue/submission rows and the login
   role tiles now respond on pointer-down (`scale`) instead of only on release.
   Buttons carry a resting shadow that lifts on hover and drops on press.
3. **Typography.** Tracking and leading are now size-specific: headings tighten
   as they grow (`-0.026em` at h1 down to `-0.002em` at h6), body stays at zero.
   Metric numerals tightened to match. Added `font-optical-sizing: auto`.
4. **Chrome as material.** The topbar is a sticky translucent layer
   (`backdrop-filter`) that content scrolls under, rather than an opaque strip.
   The modal header and the mobile drawer scrim use the same treatment.
5. **Modal arrival.** The review modal materialises (scale + fade, snap curve)
   instead of appearing instantly; the scrim fades in.
6. **Selection affordances.** Active sidebar item gets an anchored accent bar
   and tinted icon; list rows lift on hover; metric tiles gained elevation.
7. **Focus.** Added a shape-following focus ring (`--focus-ring`) for buttons,
   tabs and list rows; the outline default remains for everything else.
8. **Accessibility counterparts** for the new effects:
   `prefers-reduced-transparency` (solid chrome, blur off),
   `prefers-contrast: more` (defined borders, no glass), and a
   `prefers-reduced-motion` block that removes the transforms and the modal
   animation — the existing global rule only shortens durations and cannot do
   this.

## Verification

- `npm run build` — clean.
- Ran the app against local Postgres (`verilearn`): login screen, student
  workspace, sticky topbar scroll-under, and sidebar active state checked in the
  browser. No console errors.

## Notes / remaining risk

- `backdrop-filter` is unsupported in a few older browsers; those fall back to
  the semi-transparent background, which stays legible over the `--paper`
  surface.
- Only the student role's screens were visually checked. Supervisor, examiner,
  coordinator and admin screens use the same shared classes, so they inherit
  the changes, but they were not individually reviewed.
