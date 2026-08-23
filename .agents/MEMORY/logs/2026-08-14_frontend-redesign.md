# 2026-08-14 — Frontend redesign: "Verification Ledger" design system

Skills used: `frontend-design`, `ui-ux-pro-max`, `frontend-architecture`, `frontend-developer`.

## Changed Files

- `frontend/src/index.css` (rewritten — now the entire design system)
- `frontend/src/main.tsx` (dropped the bootstrap stylesheet import)

No component markup was changed. The redesign is delivered at the stylesheet layer,
which is possible because the markup uses one consistent class vocabulary.

## Design Direction

**Verification Ledger** — an instrument for judging evidence, not a marketing dashboard.

- **System chrome is cool ink; source material is warm vellum.** Anything the system
  asserts sits on cool surfaces. Anything quoted from the student's draft or a crawled
  source (evidence panels, the Markdown review copy, student feedback) sits on warm
  paper. A reviewer can always see which is which. This is the one deliberate
  aesthetic risk, and it earns its place: the whole product is about separating a
  claim from its evidence.
- **Identifiers are monospaced.** DOIs, scores, versions, statuses, and eyebrow labels
  use IBM Plex Mono — the audit-record voice, and the memorable type treatment.
- **Status is never colour alone.** verified / review-worthy / conflict each carry a
  text label as well as a hue, so the routing outcome survives colour blindness and
  greyscale printing.
- Type: Lexend (UI), Source Sans 3 (reading), IBM Plex Mono (data).
- Motion is 150–220ms and functional only; `prefers-reduced-motion` fully respected.

The `ui-ux-pro-max` `--design-system` query was run twice. The first query matched
"Product Review/Ratings" (e-commerce star ratings) on the word *review* and returned a
gold palette — a misroute, discarded. The second, queried as an internal workflow tool,
returned "Trust & Authority" with navy + audit-trail green, which informed the palette
and typography. Its "Enterprise Gateway" landing-page pattern was discarded: this
product is workflow screens, not a marketing site.

## Why the Stylesheet Layer

A class audit showed the markup depends on 31 class names, of which only 3
(`btn`, `form-control`, `form-select`) were defined locally — the other 28 came from
the external Material Dashboard bootstrap sheet. Rewriting `index.css` to implement
that full vocabulary therefore restyles all 22 components at once *and* removes the
dependency, rather than editing 22 files and leaving the dependency in place.

## Three Pre-existing Problems This Fixes

1. **The 403 console errors are gone.** They came from Vite refusing filesystem access
   to `bootstrap/assets/img/...` above its project root. With the dependency removed,
   the requests no longer happen at all.
2. **The frontend build is portable again.** `main.tsx` no longer imports from outside
   `frontend/`, so the Docker build context no longer *needs* to be the repository
   root (the compose setup still uses the root context; that can now be narrowed in a
   follow-up).
3. **Payload collapsed.** CSS went from 568.50 kB (86.15 kB gzip) to 20.87 kB
   (5.33 kB gzip), and a 531 kB JPG plus a 97 kB SVG left the bundle.

## Defects Found and Fixed During Visual Review

Caught by screenshotting the running app, not by reading code:

- Role cards rendered "**Student**Upload thesis versions…student" on one line — the old
  sheet made the inner `<strong>`/`<small>` block-level. Restored as an explicit stack.
- Workflow steps rendered "SubmissionNext" for the same reason.
- The sidenav showed list bullets (`ul.navbar-nav > li.nav-item`).
- An `all: unset` rule written for legacy structural classes was removed before it
  shipped: the `<aside>` carries both `.navbar` and `.app-sidenav`, so it would have
  stripped the shell's own layout. Structural legacy names are now left undefined,
  which is inert with bootstrap gone.

## Two Bugs Shipped and Fixed After User Review

The first pass was reviewed only at a 984px-wide viewport, and shipped broken on a
wide screen. The user caught it. Both causes, and the fixes:

1. **`.auth-grid` overrode `.row`.** The element carries `row g-4 … auth-grid` and
   holds three bootstrap columns (`col-lg-4` + `col-lg-5` + `col-lg-3` = 12). Setting
   `display: grid; grid-template-columns: 1.05fr 0.95fr` on `.auth-grid` overrode the
   row's flex layout: three children were forced into two tracks, and each `col-*`
   percentage then resolved against a *track* rather than the row — 33% of 540px =
   180px. Columns collapsed to one word per line and the card overflowed its column.
   `.auth-grid` now only tunes alignment and lets `.row`/`.col-*` own the layout.

2. **The Sign in button was invisible.** Its classes are `btn bg-gradient-primary`,
   and the legacy mapping made `.bg-gradient-primary` a 12%-white overlay — right for
   the active sidenav link on dark ink, but on a white card it rendered white text on
   near-white. `.bg-gradient-primary` is now the signal blue, with the translucent
   treatment scoped to `.nav-link`.

Both are the exact failure the `frontend-design` skill warns about: CSS classes that
cancel each other out when one element carries two systems' class names.

## Verification

- Layout verified by reading computed geometry, not just screenshots: at 1900px and
  1440px the columns measure 357 / 446 / 268 (the intended 4-5-3 split); at 375px all
  three stack to full width. `scrollWidth === innerWidth` at every width — no
  horizontal overflow.
- Submit button computed style confirmed as `rgb(27,76,161)` on `rgb(255,255,255)`.
- **Wide-viewport sweep of every screen**, after the two bugs above were fixed:
  - *Static:* scanned all `.tsx` for elements carrying a custom layout class on the
    same element as `row`/`col-*`. `LoginPage.tsx:38` (`auth-grid`) was the only
    collision in the codebase, and it is fixed. No others exist.
  - *Runtime, at 1900×1000:* Login, Student, Supervisor, Admin, Examiner, Coordinator,
    and the shared Dashboard were each loaded and audited for horizontal overflow,
    sub-170px cards/columns, clipped content (`scrollWidth > clientWidth`), and
    invisible buttons (the 12%-white background outside the sidenav). All seven
    returned clean on every check.
- `npm run build` — passes. `npm run lint` — passes, zero output.
- Visual review in a real browser against the running Docker stack: login screen, all
  five role cards, student workspace (form, stepper, status, feedback, submissions,
  assigned supervisor), supervisor workspace (assigned submissions, review queue,
  analytics, review-evidence panel).
- Network log confirms no `@fs/repo/bootstrap` requests remain and `/api/health`
  still returns 200 through the container proxy.

## Notes / Risks

- Fonts load from Google Fonts via `@import`. Offline development falls back to the
  system stack; if that matters, self-host or add `@fontsource`.
- ~30 legacy Material Dashboard class names remain in the markup. They are inert, and
  a compatibility block covers the handful that still need to look like something.
  Removing them from the markup is safe cleanup for a later pass.
- Dark mode is not implemented. The tokens are structured to support it (every colour
  is a variable) but no dark palette is defined yet.
- `bootstrap/` (28 MB) is now unreferenced by the frontend. It is left in the
  repository rather than deleted, because that is the user's call, not mine.
- Screens not yet visually reviewed with populated data: Admin, Examiner, Coordinator,
  and the review-detail panel with a real routed case. They build and lint cleanly and
  share the same components, but the dense evidence layout deserves a look once there
  is a flagged submission to render.
