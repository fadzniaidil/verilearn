# Visual Language

## Risk semantics

Risk color is meaning, not decoration, and maps to the routing bands:

| Band | Total | Treatment |
| --- | --- | --- |
| High | 0-8 | Strongest emphasis, prioritized in queue ordering. |
| Medium | 9-14 | Clear but secondary emphasis. |
| Low | 15-20 | Calm treatment; auto-approved only when confidence is high. |

Low confidence and conflicting signals must be visibly distinct from a clean low-risk result
even when the band is the same. Never rely on hue alone - pair color with a label or icon so
the state survives color-blind viewing and greyscale printing.

## Typography and spacing

- One type scale across the app; supervisor tables use the tighter end of it.
- Numbers in tables are tabular-aligned so scores and counts scan vertically.
- Panels share consistent padding; grouping comes from spacing before it comes from borders.

## Current debt

`frontend/src/index.css` is a large Bootstrap/Material-style stylesheet rather than Tailwind
utilities, and `main.tsx` imports a Material dashboard sheet from outside `frontend/`. New
work should use Tailwind utilities and existing components; do not extend the legacy sheet.
Migration is a tracked gap in `ARCHITECTURE.md`, not something to solve incidentally.
