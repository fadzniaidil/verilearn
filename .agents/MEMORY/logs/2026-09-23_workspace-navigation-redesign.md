# Workspace navigation redesign

## Changed files

- `frontend/src/App.tsx`
- `frontend/src/index.css`

## What changed

- Reworked the shared sidebar with workspace context, a navigation section label, compact icon tiles, a visible active state, and a refined collapse control.
- Rebuilt the top bar around role/page breadcrumbs, connection status, signed-in identity, and a dedicated sign-out control.
- Preserved the navigation API, role-based menu visibility, route handling, and mobile drawer behavior.

## Verification

- Ran `npm run build` and `npm run lint` in `frontend/` successfully.
- Reviewed the live Admin workspace in the local browser.
