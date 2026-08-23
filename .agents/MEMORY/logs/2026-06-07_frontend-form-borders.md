# 2026-06-07 Frontend Form Borders

## Changed Files

- `frontend/src/index.css`
- `.logs/2026-06-07_frontend-form-borders.md`

## What Changed

- Added consistent visible borders for Bootstrap form controls used across login, student submission, upload, supervisor review, analytics, and admin assignment forms.
- Added matching focus styling with a teal focus ring.
- Added disabled styling so inactive form controls remain visibly framed.

## Verification

- Ran `npm run build` from `frontend/`; build completed successfully.
- Started Vite with `npm run dev -- --host 127.0.0.1`.
- Confirmed the running Vite CSS contains the new `.form-control` and `.form-select` border, focus, and disabled rules.

## Notes

- The in-app Browser plugin did not expose a callable browser tool in this session, and Playwright was not installed locally, so visual verification was limited to served CSS inspection.
- Vite reported an existing missing source-map warning for `bootstrap/assets/css/material-dashboard.css` referencing `dashboard-pro.css.map`; this was not caused by the form border change.
