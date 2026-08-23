# Fix research papers navigation

## Summary

Fixed role navigation returning HTTP 500 after the Research Papers page was added to database-driven navigation but omitted from backend page-key validation.

## Changed files

- `backend/app/schemas/navigation.py`: recognizes the implemented `research-papers` page key.
- `frontend/src/pages/MenuManagementPage.tsx`: exposes the same page key in menu administration.

## Verification

- Navigation endpoints were exercised with the demo supervisor session.
- Backend tests, frontend lint, and frontend production build passed.
