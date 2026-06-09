# Frontend Crawler Settings Admin

Date: 2026-06-07

## Changed Files

- `frontend/src/api/admin.ts`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
- `docs/crawler-routes-plan.md`
- `MEMORY.md`

## Summary

- Added frontend API helpers for `GET /api/admin/crawler-settings` and `PATCH /api/admin/crawler-settings`.
- Added an Admin workspace crawler settings panel for enabled databases, default database, English-only mode, PDF download enablement, download directory, timeout, user agent, source URLs, Crossref mailto, and optional API keys.
- Kept API key values write-only in the UI; existing keys show configured/not configured placeholders.
- Added compact styling for crawler source toggles and checkbox controls.

## Verification

- Ran `npm run build`: passed.
- Ran backend `python -m compileall app && uv run pytest`: 30 passed, 1 skipped.

## Notes

- The frontend sends API key fields only when an admin enters a new value, so saving unrelated settings does not clear existing keys.
