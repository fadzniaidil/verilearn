# Crawler Settings Sidebar Menu

Date: 2026-06-07

## Changed Files

- `frontend/src/App.tsx`
- `docs/crawler-routes-plan.md`
- `MEMORY.md`

## Summary

- Added `Crawler Settings` as a dedicated sidebar menu item for admin users.
- Moved the crawler runtime settings form out of the Admin workspace and into its own page.
- Kept the same controls for enabled databases, default database, English-only mode, PDF download enablement, source URLs, timeout, user agent, and optional API keys.
- Added a small configured-key status panel for Scopus, IEEE Xplore, and SerpAPI.

## Verification

- Ran `npm run build`: passed.
- Ran backend `python -m compileall app && uv run pytest`: 30 passed, 1 skipped.

## Notes

- The sidebar item uses the same `users:manage` permission as the Admin page.
