# 2026-06-07 Optional Docling Startup Fix

## Changed Files

- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/README.md`
- `backend/app/services/parsing/markdown_converter.py`
- `backend/app/tests/test_submissions.py`
- `MEMORY.md`
- `.logs/2026-06-07_optional-docling-startup-fix.md`

## What Changed

- Moved `docling` from the default backend dependency set into the optional `document-conversion` extra.
- Kept API startup and text/Markdown upload workflows available on Intel macOS where the locked Docling/Torch wheel set cannot install.
- Added a clearer runtime error for PDF/DOCX Markdown conversion when Docling is not installed.
- Updated backend documentation to use plain `uv sync` for local startup and `uv sync --extra document-conversion` only on supported platforms.
- Marked the Docling-dependent DOCX conversion test as skipped when the optional dependency is absent.
- Recorded the optional Docling decision in project memory.

## Verification

- Ran `uv lock --python /usr/local/bin/python3.12`.
- Ran `uv sync --python /usr/local/bin/python3.12` successfully without installing Docling/Torch.
- Started `uv run uvicorn app.main:app --reload` successfully.
- Verified `GET /api/health` returned `{"status":"ok","service":"hitl-svf-backend"}`.
- Ran `uv run pytest`: 24 passed, 1 skipped, 1 warning.

## Notes

- PDF/DOCX Markdown conversion remains available through the `document-conversion` extra on platforms with compatible Docling/Torch wheels.
- Without the extra, PDF/DOCX uploads are still stored as versioned thesis records, but Markdown conversion is recorded as failed and can be regenerated later.
