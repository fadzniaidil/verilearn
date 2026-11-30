# NALI thesis extraction preflight — 2026-10-25

## Changed files

- `backend/app/services/parsing/docx_parser.py`: recognize `LIST OF REFERENCES` as a bibliography heading.
- `backend/app/tests/test_bibliography_parser.py`: regression test for that heading.
- `backend/app/services/parsing/markdown_converter.py`, `backend/app/services/parsing/documents.py`, `backend/app/tests/test_pdf_text_layer.py`: searchable-PDF text path, resource cleanup, and human-review uncertainty flag.
- `backend/pyproject.toml`, `backend/uv.lock`: explicit optional `pypdfium2` dependency.
- `ARCHITECTURE.md`, `docs/project-plan.md`: document the searchable-PDF path and fallback.
- `NALI-thesis/pilot-preflight-2026-10-25.md` and `NALI-thesis/app-local-extraction-2026-10-25.md` (Git ignored): private, local extraction diagnostics for 30 real theses and application conversion counts for 24 PDFs. It contains filenames and counts, not thesis text.

## Verification

- 79 focused parsing, submission, and scoring tests passed.
- The affected real PDF changed from zero extracted references to 52 in the quick text-layer preflight.
- The 28 PDFs have selectable text on 5,680 of 5,799 pages. The application converter processed 24 through the new text path; four require Docling/OCR.

## Remaining risks

- Quick PDF text-layer counts do not validate Docling conversion, Crossref results, scoring, or review routing.
- Full Docling conversion, including a no-OCR trial, was too slow for the pilot PDF. The new fast path converted two representative searchable PDFs locally; PDFs without sufficiently complete text still depend on the slow Docling fallback.
- Existing demo student accounts are not a verified identity mapping for the thesis filenames. No real thesis was uploaded to the database or assigned to a student account.
