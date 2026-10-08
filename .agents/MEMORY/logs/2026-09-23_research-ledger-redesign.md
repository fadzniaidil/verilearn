# Research-ledger interface redesign

## Changed files

- `frontend/src/index.css`
- `frontend/src/App.tsx`
- `frontend/src/components/DataTable.tsx`
- `frontend/src/components/PageHeader.tsx`

## What changed

VERILEARN now uses a scholarly research-ledger visual system: archival navy navigation, citation-gold hierarchy accents, warm source-evidence surfaces, Crimson Pro display typography, and Atkinson Hyperlegible for operational text. The review queue gained stronger table hierarchy and scanning states. The shell includes a keyboard skip link and an SVG mobile-menu icon.

## Verification

- `npm run build` passed in `frontend`.
- Visually inspected the live student workspace at desktop width after the redesign.
- Existing reduced-motion styles continue to disable motion for users who request it.

## Notes

The redesign intentionally keeps status labels and human-review routing explicit; visual polish never changes the framework's human-in-the-loop decisions.
