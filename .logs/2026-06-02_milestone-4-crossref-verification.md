# 2026-06-02 Milestone 4 Crossref Verification

Changed files:

- `backend/app/core/config.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/db/migrations/003_reference_verification.sql`
- `backend/app/schemas/analysis.py`
- `backend/app/services/parsing/documents.py`
- `backend/app/services/references/__init__.py`
- `backend/app/services/references/crossref.py`
- `backend/app/services/references/verification.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-02_milestone-4-crossref-verification.md`

Summary:

- Added Crossref reference verification for extracted document references.
- Added `crossref_lookup_cache` and `reference_verifications` tables.
- Added `POST /api/submissions/{id}/verify-references`.
- Enriched analysis responses with each reference's latest verification result.
- Added DOI-first lookup and bibliographic fallback lookup through a configurable Crossref client.
- Added match confidence and explicit statuses for verified, uncertain, conflict, not found, and lookup failure cases.
- Added frontend controls to verify references and show Crossref status, metadata, confidence, and uncertainty flags.

Verification:

- Ran `uv run pytest` in `backend/`: 7 passed, 1 upstream deprecation warning from FastAPI/Starlette TestClient.
- Ran `npm run build` in `frontend/`: build passed.

Notes:

- Crossref's public REST API was checked from official Crossref documentation.
- High-confidence Crossref matches are still evidence for review and later scoring, not final academic judgement.
- Bibliographic matching is conservative and should be expanded before relying on it for nuanced supervisor workflows.
