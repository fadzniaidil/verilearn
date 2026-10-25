# Submission progress status

## Changed files

- `frontend/src/pages/DashboardPage.tsx`

## What changed

- Replaced the dashboard's generic workflow completion shortcut with state derived from the current thesis version and parsed reference records.
- AI verification now distinguishes queued, running, complete, failed, and not-started states.
- Reference crawl now distinguishes a complete Crossref check, incomplete Crossref evidence, unresolved sources needing fallback evidence, and fallback evidence already assessed.
- Labeled the tracker as selected-submission progress so an admin dashboard is not mistaken for a programme-wide workflow state.

## Verification

- `npm run build` and `npm run lint` completed successfully in `frontend/`.
- Reviewed the updated Admin dashboard in the local browser.
