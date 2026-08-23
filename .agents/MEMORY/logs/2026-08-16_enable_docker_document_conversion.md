# Enable Docker document conversion

## Summary

Enabled dependency-light DOCX-to-Markdown conversion in both backend Docker targets using the existing `python-docx` runtime dependency. Docling remains optional for PDF conversion.

## Changed files

- `backend/app/services/parsing/markdown_converter.py`: converts DOCX paragraphs and tables without Docling.
- `backend/app/tests/test_submissions.py`: makes DOCX conversion a required integration test.
- `backend/Dockerfile`: documents the native DOCX and optional PDF converter split.
- `ARCHITECTURE.md`: records the converter split.

## Verification

- Rebuilt the backend image and verified `python-docx` conversion inside the running container.
- Regenerated a Markdown review copy through the live API.

## Remaining notes

- PDF conversion still requires the optional Docling extra; its large ML dependency set is intentionally excluded from the default Docker image.
