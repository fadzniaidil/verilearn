---
version: "1.0"
name: "VERILEARN — Clear evidence"
updated: "2026-09-25"
description: "A calm academic workspace for versioned drafts, source verification, and human review."
implementation:
  theme: frontend/src/workspace.css
  foundation: frontend/src/index.css
  entry: frontend/src/main.tsx
---

# VERILEARN design system

This is the current design direction for VERILEARN. It replaces the earlier Together AI
infrastructure reference with a visual language grounded in academic writing and review.
For implementation notes and review scenarios, see [Frontend design](docs/frontend-design.md).

## Purpose and character

Help students understand their draft's status and next revision, and help supervisors
inspect evidence and make accountable decisions. The interface should feel calm, readable,
and precise. Keep the next action prominent and uncertainty visible.

The signature is an annotated research page at sign-in, connected to the numbered learning
cycle inside the workspace. The editorial headline gives the entry screen personality;
operational screens use compact, familiar controls and clear data hierarchy.

AI checks support academic judgement. Medium-risk, high-risk, low-confidence, and conflicting
results require human review. A completed check must never look like final approval.
Distinguish fabricated or unsupported AI output from repeated student citation mistakes.

## Colour tokens

Use the CSS variables rather than introducing independent component palettes.

| Role | CSS token | Value |
| --- | --- | --- |
| Page canvas | `--paper` | `#f3f6fb` |
| Card / document surface | `--surface` | `#ffffff` |
| Recessed surface | `--surface-sunken` | `#edf2f8` |
| Primary text / emphasis surface | `--text`, `--ink-900` | `#172d4d` |
| Secondary text | `--text-2` | `#53657c` |
| Supporting labels | `--text-3` | `#63758b` |
| Standard boundary | `--line` | `#dfe6ef` |
| Input / stronger boundary | `--line-strong` | `#bdcbdc` |
| Primary action / link | `--signal` | `#245dcc` |
| Selected / interactive tint | `--signal-bg` | `#edf3ff` |
| Selected boundary | `--signal-line` | `#b7cdf6` |

The sidebar uses `#eaf0f8`. Navy emphasis surfaces are reserved for focused next-action
panels; the rest of the workspace remains light. The current design has no dark-mode toggle.

### Semantic states

Semantic tokens remain defined in `index.css`. Every colour must be accompanied by a
readable state label; never make colour the only way to understand a result.

| Meaning | Text | Background | Border |
| --- | --- | --- | --- |
| Verified / low risk | `--verify: #0b6b52` | `--verify-bg: #e4f2ec` | `--verify-line: #a9d5c6` |
| Caution / medium risk | `--caution: #8f5407` | `--caution-bg: #fbf0dd` | `--caution-line: #e6c68c` |
| Conflict / high risk | `--conflict: #a02318` | `--conflict-bg: #fbe9e6` | `--conflict-line: #eab5ad` |

“Verified” describes evidence from a specific check. It does not mean a thesis has been
approved. Keep source, confidence, missing checks, and human decisions distinguishable.

## Typography

- **Interface and body:** `--font-ui` and `--font-body` use
  `-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif`.
- **Editorial display:** `--font-display` uses
  `'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, serif`.
  Use it sparingly on the sign-in headline and research-page illustration.
- **Identifiers and technical labels:** `--font-mono` uses
  `'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace`.
  Reserve it for provenance, versions, scores, and compact existing data labels.

| Treatment | Implemented size | Weight / leading |
| --- | --- | --- |
| Sign-in display | `clamp(2.7rem, 4.4vw, 4.25rem)` | 500 / 1.09; tracking −0.045em |
| Workspace page title | `clamp(1.65rem, 2.5vw, 2.15rem)` | 650 / 1.2; tracking −0.04em |
| Sign-in form heading | 1.85rem | 650 / 1.2 |
| Default body | 1rem | 400 / 1.55 |
| Standard button | 0.85rem | 600; sentence case |
| Cycle label | 0.82rem | 650 |
| Cycle status | 0.72rem | regular; explicit status text |

The sign-in display steps down to 2.8rem at 900px and 2.6rem at 700px.
Keep body tracking near zero and tighten larger headings. Avoid long uppercase or
monospaced passages. Labels should remain readable when text size increases.

## Shape, spacing, and depth

| Token | Value | Usage |
| --- | --- | --- |
| `--r-sm` | 10px | Buttons, inputs, navigation |
| `--r-md` | 14px | Cards, tables, progress steps |
| `--r-lg` | 20px | Emphasis and progress sections |
| `--r-pill` | 999px | Compact status pills |

The toolbar uses a 16px radius and the sign-in form uses 24px. Badges use 6px.
Use rem-based spacing around text, with compact related controls and larger separation
between tasks. Typical card padding is 1–1.5rem; the sign-in form scales from 1.5–2.5rem.

`--shadow-1` is `0 2px 5px #172d4d04, 0 8px 24px #172d4d04`.
`--shadow-2` is `0 8px 32px #172d4d08`.
Depth is subtle and functional. Some legacy card classes explicitly suppress shadows.

The sticky toolbar uses `#ffffffd9` with 20px backdrop blur. Keep content legible beneath
it and provide solid treatments for reduced transparency and increased contrast.

## Layout and responsive behaviour

The desktop shell has a 15.5rem sidebar, flexible content, and a maximum content width
of 1440px. Navigation shows the current role, meaningful icons, text labels, and a white
active surface with blue text. The toolbar carries page context, connection state,
signed-in identity, and sign-out.

At 900px and below, navigation becomes an off-canvas drawer. It starts closed and dismisses
on selection, Escape, or the scrim. The collapsed drawer is hidden from keyboard access.
The toggle exposes its expanded state and the navigation it controls.

At 700px and below, sign-in becomes a single column with the form ahead of the explanatory
illustration. Student summary cards use two columns. Learning-cycle cards use one column
per stage on wide screens, three at 1100px and below, and two at 700px and below.

Wide evidence tables scroll within their containers. Preserve readable columns and
routing explanations rather than compressing them into a few characters per line.

## Workflow surfaces

### Sign-in

Use the shared VERILEARN logo, editorial introduction, annotated document illustration,
and a focused white form. Compact radio choices select the role; a nearby summary explains
that role's work. Existing demo credentials update with the selected role and are labelled
as demo credentials. Username and password are required. Provide a labelled password
visibility toggle and a clear loading state.

The six-stage learning cycle is available through native disclosure content. Its sequence
is meaningful: submission, AI verification, reference crawl, risk routing, supervisor
review, reflection and revision. A new revision returns to submission as a new version.

### Dashboard and student workspace

Lead the dashboard with the next action, followed by the selected submission's progress.
Derive progress from recorded work; do not invent completion or imply that one submission
represents the whole programme.

Student screens prioritize submissions, current status, revision actions, feedback, and
version history. Keep summary tiles quiet and concise. Every revision remains a separate
record. Explain what a student can do now, including when they are waiting for review.

### Supervisor review

Keep the review queue searchable and scannable. Show thesis, risk, score and confidence,
routing reason, date, and status. Review titles are real buttons with accessible names,
so a case can be opened with a keyboard.

Keep citations and source evidence close to their explanations, rubric, confidence,
and decision controls. Preserve missing-check notices and conflicting signals. Human
decisions and comments must remain explicit and separate from automated findings.

### Shared controls and feedback

- Primary actions use blue; existing navy workflow actions remain supported. Secondary
  actions use white surfaces and outlined boundaries.
- Buttons use direct, sentence-case labels and immediate press feedback. Standard
  buttons have a 42px minimum height, inputs 44px, sign-in submission 48px, and nav rows 46px.
- Inputs use `#fbfcfe`, visible labels, stronger boundaries, and a blue focus treatment.
- Learning-cycle cards show a number or completion mark plus a label and textual state.
- Empty states explain the next step. Errors name the problem and a practical recovery.
  Loading states expose ongoing work and prevent duplicate submissions where appropriate.
- Illustrative sign-in content must never be presented as a real verification result.

## Motion and accessibility

State transitions use the existing 180ms motion token; press feedback is faster and restrained.
Avoid decorative looping animation. The current frontend does not introduce a spring or
gesture library.

Buttons, links, and disclosure summaries have visible focus outlines. Keep semantic radio
groups, form labels, expanded states, and review buttons intact. Status remains readable
without colour. Test keyboard navigation and responsive layout in the real workflow.

Respect these preferences:

- `prefers-reduced-motion: reduce`: remove animations and press transforms; make transitions
  effectively immediate and disable smooth scrolling.
- `prefers-reduced-transparency: reduce`: render the toolbar solid white without blur.
- `prefers-contrast: more`: strengthen secondary text and boundaries and use a solid toolbar.

These treatments are implemented safeguards, not a claim of a completed accessibility audit.

## Implementation and maintenance

`frontend/src/main.tsx` imports `index.css` followed by `workspace.css`.
The first provides the legacy layout vocabulary and semantic foundations; the second
provides the current visual tokens and component treatments. Tailwind components consume
the same CSS variables.

Keep future visual changes consistent with this document and
[the implementation notes](docs/frontend-design.md). Preserve API contracts, risk routing,
version history, and supervisor authority during presentation changes.

Validate with a production build and lint when code changes. Review sign-in, student
and supervisor workflows at desktop and narrow widths; check role selection, password
visibility, queue filtering, keyboard case opening, and mobile drawer dismissal.
The repository currently uses live workflow screens for component review, without Storybook.
