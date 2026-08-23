# Remove Crawler Surface

## Changed Files

- `backend/app/main.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/api/routes/admin.py`
- `backend/app/core/config.py`
- `backend/app/schemas/admin.py`
- `backend/app/services/admin.py`
- `backend/app/services/references/__init__.py`
- `backend/app/services/references/verification.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/App.tsx`
- `frontend/src/api/admin.ts`
- `frontend/src/api/submissions.ts`
- `frontend/src/index.css`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `docs/database-plan.md`
- `AGENTS.md`
- `MEMORY.md`
- `backend/app/db/migrations/013_reference_verification_evidence.sql`

## Summary

- Removed standalone crawler routes, schemas, services, runtime settings, PDF download indexing, and source discovery files.
- Removed `POST /api/submissions/{id}/crawl-references`; retained `POST /api/submissions/{id}/verify-references`.
- Refactored reference verification to assess Crossref lookups directly and store generic verification evidence.
- Removed the frontend crawler settings page and crawler-specific evidence wording.
- Updated project docs and memory to use reference verification language.

## Verification

- Ran `uv run pytest -q` in `backend`: 24 passed, 1 skipped.
- Ran `npm run build` in `frontend`: passed.

## Notes

- Existing reference verification remains Crossref / DOI based.
- Missing, failed, uncertain, and conflicting verification results remain review-worthy for HITL review.
