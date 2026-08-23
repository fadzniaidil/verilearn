# OpenDataLoader and Docling Markdown Pipeline

## Changed Files

- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/app/services/parsing/markdown_converter.py`
- `backend/app/services/submissions.py`
- `backend/app/schemas/submissions.py`
- `backend/app/db/migrations/012_markdown_parser_engine.sql`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added `opendataloader-pdf` and `docling` as backend dependencies.
- Updated PDF-to-Markdown conversion to try OpenDataLoader first, Docling second, and `pypdf` as a minimal fallback.
- Stored the parser engine and conversion warnings on each thesis version with `markdown_engine` and `markdown_warnings`.
- Displayed the Markdown parser engine in the student submission version list.
- Documented that OpenDataLoader needs Java at runtime; Java was not installed in the local environment on 2026-06-03, so local conversion may fall through to Docling or `pypdf`.

## Verification

- Ran `uv run pytest` in `backend`: 25 passed, 1 warning.
- Ran `npm run build` in `frontend`: build passed.

## Notes

- The original uploaded file remains the audit source. Markdown is a readable review artifact for student/supervisor workflows and future second-brain retrieval.
- The Docling dependency brings a heavier conversion stack; monitor install size and runtime behavior as the MVP stabilizes.
