# VERILEARN: Clear evidence

The September 2026 frontend refresh serves students revising thesis drafts and supervisors
reviewing uncertain evidence. The workspace's job is to make the next action easy to find
while keeping the evidence and its uncertainty visible.

## Visual system

- Canvas: mist blue `#f3f6fb`; surfaces: white `#ffffff`.
- Text: navy `#172d4d`; secondary text: slate `#53657c`.
- Actions: research blue `#245dcc`; boundaries: cool grey `#dfe6ef`.
- Operational typography uses the platform system sans. Sign-in uses Iowan Old Style /
  Palatino / Georgia for its restrained editorial headline. Existing monospaced identifiers
  remain suitable for version numbers, provenance, and scores.
- Rounded cards, consistent controls, and a translucent sticky toolbar establish hierarchy.
- The signature is an annotated research page at sign-in, connected to the numbered learning
  cycle inside the workspace. It describes the product without inventing analysis results.

The canonical palette, component rules, and interaction guidance are in [DESIGN.md](../DESIGN.md). Current
presentation lives in `workspace.css`, imported after the legacy structural `index.css`.
This separate layer preserves existing workflow markup while centralizing the new theme.

## Interaction and accessibility

The dashboard leads with the next action. Role selection updates sign-in guidance and the
existing demo credentials. The password visibility control is a labelled toggle. The learning
cycle is available as native disclosure content. Review case titles are real buttons so the
queue works with a keyboard as well as a pointer.

Mobile navigation closes on selection, Escape, and the scrim. A collapsed drawer is hidden
from keyboard navigation. Focus indicators, labelled risk colours, reduced motion,
reduced transparency, and increased contrast treatments are included. Cards reflow on narrow
screens; wide evidence tables retain local horizontal scrolling.

No API contracts, stored academic records, or routing rules change in this refresh.

## Component review scenarios

Use the existing demo roles: inspect sign-in selection, password toggle, student summary and
version tabs, dashboard progress, supervisor queue search/sorting, and opening a case.
Check at desktop and 390px width. Use Tab/Enter on a review title and Escape on mobile
navigation. The project does not have Storybook; these live workflow screens serve as the
component review surface without introducing another build system.
