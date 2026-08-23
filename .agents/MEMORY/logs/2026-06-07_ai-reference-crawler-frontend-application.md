# 2026-06-07 AI Reference Crawler Frontend Application

## Changed Files

- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
- `.logs/2026-06-07_ai-reference-crawler-frontend-application.md`

## What Changed

- Added frontend typing for `reference_verifications.evidence_json`.
- Applied the AI Reference Crawler evidence to the supervisor review interface.
- Review references now show verification status, confidence, searched sources, indexed sources, DOI match, title similarity, author overlap, year match/conflict, and planned sources not checked.
- Added compact evidence chip styling for crawler metadata.

## Verification

- Ran `npm run build` from `frontend/`; build completed successfully.
- Ran `uv run pytest` from `backend/`: 24 passed, 1 skipped, 1 warning.

## Notes

- The UI keeps planned-but-disabled crawler sources visible so supervisors understand Crossref is the active MVP source and other academic databases were not queried.
- Vite still reports existing unresolved Leaflet image references during production build; these warnings predate this change and do not block the build.
