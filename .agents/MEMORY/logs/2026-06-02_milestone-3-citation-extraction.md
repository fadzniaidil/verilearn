# 2026-06-02 Milestone 3 Citation Extraction

Changed files:

- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/app/api/routes/submissions.py`
- `backend/app/db/migrations/002_parsing_schema.sql`
- `backend/app/schemas/analysis.py`
- `backend/app/services/parsing/__init__.py`
- `backend/app/services/parsing/docx_parser.py`
- `backend/app/services/parsing/documents.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-02_milestone-3-citation-extraction.md`

Summary:

- Added DOCX-first citation and bibliography parsing with `python-docx`.
- Added parsed document, citation, and document reference persistence tied to thesis versions.
- Added `POST /api/submissions/{id}/analyze` and `GET /api/submissions/{id}/analysis`.
- Stored unsupported formats and parser failures as explicit uncertainty flags.
- Added frontend actions to run analysis, refresh analysis, and view extracted citations/references.
- Added backend tests for DOCX extraction and unsupported-format parser uncertainty.

Verification:

- Ran `uv run pytest` in `backend/`: 5 passed, 1 upstream deprecation warning from FastAPI/Starlette TestClient.
- Ran `npm run build` in `frontend/`: build passed.

Notes:

- Parser coverage is intentionally conservative and focused on MVP DOCX support.
- Citation extraction currently handles common APA-like parenthetical and narrative citations.
- Bibliography parsing depends on a recognizable `References`, `Bibliography`, `Reference List`, or `Works Cited` heading.
