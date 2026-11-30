# NALI development pilot — 2026-10-25

## Changes

- Added fast `pypdfium2` text-layer conversion for mostly searchable PDFs and bibliography line joining in `backend/app/services/parsing/markdown_converter.py`; added bounded CPU Docling OCR in `backend/app/services/parsing/docling_worker.py` with configurable 100-page and 600-second defaults in `backend/app/core/config.py`.
- Improved bibliography parsing and uncertainty flags in `backend/app/services/parsing/docx_parser.py` and `backend/app/services/parsing/documents.py`; preserved review status on reparse.
- Kept unscorable submissions in human review without inventing a rubric score in `backend/app/services/verification_run.py` and `backend/app/services/auto_verification.py`.
- Retried malformed AI claim-analysis batches in smaller groups in `backend/app/services/claims/analysis.py`; adjusted provider error wording in `backend/app/services/claims/ai_provider.py`.
- Updated optional dependency configuration and tests in `backend/pyproject.toml`, `backend/uv.lock`, and relevant `backend/app/tests/` files; updated `ARCHITECTURE.md`, `docs/project-plan.md`, `MEMORY.md`, and `backend/README.md`.
- Ran local, Git-ignored scripts and saved a private report and pilot supervisor credentials in `NALI-thesis/`. Original thesis files were not modified.

## Verification

- 30 labelled development submissions uploaded. 29 parsed successfully. 26 had references, received Crossref checks and rubric scores, and were routed to human review. Three parsed drafts had no extracted references; one 219-page scan-heavy PDF was deferred before OCR. All four remain unscored and `review_required`. The supervisor's assigned-submission route includes all 30; the scored review queue includes the 26 scored cases.
- A full parse, Crossref verification, AI reference plausibility, claim analysis, scoring, and routing run completed for A22MJ4005. The malformed claim batch was retried successfully.
- Backend full suite: 414 passed, one Starlette deprecation warning. Subsequent focused suites: 43 passed and 7 passed after OCR bounding changes. `git diff --check` passed.

## Remaining notes

- The four unscored drafts appear in assigned submissions rather than the scored review queue. A supervisor must inspect them manually; no academic decisions were recorded.
- The PDF text-layer path can omit figures, layout, and scanned pages; its uncertainty flags require human review. Crossref matches and rubric scores are prioritization signals, not academic marks or misconduct findings.
