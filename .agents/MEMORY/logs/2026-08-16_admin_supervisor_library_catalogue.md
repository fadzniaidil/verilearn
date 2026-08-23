# Admin and Supervisor Research-Library Catalogue

## Changed files

- `backend/app/schemas/research_library.py`
- `backend/app/services/second_brain/research_library.py`
- `backend/app/services/second_brain/__init__.py`
- `backend/app/api/routes/research_library.py`
- `backend/app/main.py`
- `backend/app/tests/test_submissions.py`
- `backend/app/tests/test_health.py`
- `frontend/src/api/researchLibrary.ts`
- `frontend/src/components/ResearchLibraryCataloguePanel.tsx`
- `frontend/src/pages/SupervisorPage.tsx`
- `frontend/src/App.tsx`
- `ARCHITECTURE.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

Added an authenticated safe catalogue of papers ingested into the project-native second brain.
Admins and supervisors can list bibliographic metadata, source count, DOI, OA/license status,
human-review state, content-extraction state, and linked thesis-reference count. The response
omits local file paths, extracted content, admin actor IDs, and cross-student thesis details.

The supervisor workspace includes an Ingested Research Papers panel. The existing admin
research-library panel continues to provide ingestion and content-management controls.

## Verification

- Backend role and response-redaction tests added for student, supervisor, and admin access.
- Closed the health-test application lifespan correctly to prevent PostgreSQL cleanup deadlocks.
- Full backend suite, frontend production build, targeted lint, Docker configuration, and diff
  checks recorded after final validation.
