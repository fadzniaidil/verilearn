# Docling-Only Markdown Conversion

## Changed Files

- `backend/app/services/parsing/markdown_converter.py`
- `backend/app/tests/test_submissions.py`
- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Removed OpenDataLoader and `pypdf` from the Markdown review-copy pipeline.
- Updated PDF and DOCX Markdown conversion to use Docling directly.
- Kept direct text handling for `.txt`, `.md`, and other `text/*` uploads.
- Left `python-docx` installed because the citation extraction parser and tests still use it.
- Updated project documentation to describe Docling as the focused document conversion engine.

## Verification

- Ran `uv run pytest` in `backend`: 25 passed, 1 warning.
- Ran `npm run build` in `frontend`: build passed.

## Notes

- The original uploaded thesis/work file remains the audit source. The generated Markdown file is a readable review artifact for student and supervisor workflows.
