# Frontend Visual Polish

## Changed Files

- `frontend/src/App.tsx`
- `frontend/src/index.css`

## Summary

- Improved the role login screen with a stronger product entry layout, role cards, selected-role identity mark, and visual academic-safety panel.
- Polished the authenticated shell with a richer background, styled sidebar, glass top bar, role accents, and more consistent card treatment.
- Added page intro headers for Student, Supervisor, Admin, Examiner, and Coordinator pages.
- Improved dashboard metric cards, review queue items, empty states, upload zone, and evidence panel styling.
- Kept workflow behavior, roles, and permissions unchanged.

## Verification

- Ran `npm run build` in `frontend/`: passed.
- Ran `uv run pytest` in `backend/`: 18 tests passed.

## Notes and Risks

- Vite still reports unresolved Leaflet image references from bundled Bootstrap dashboard CSS during production build, but the build completes successfully.
- This pass is visual only; production authentication and backend authorization enforcement remain future work.
