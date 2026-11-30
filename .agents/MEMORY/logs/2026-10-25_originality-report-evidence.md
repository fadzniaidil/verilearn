# Originality-report PDF evidence repair — 2026-10-25

## Changes

- `backend/app/services/parsing/markdown_converter.py` now recognizes an explicit originality-report wrapper before a substantial, mostly searchable thesis suffix. It extracts the suffix, records omitted leading pages and unreadable selected pages, and keeps the submission in human review.
- `backend/app/services/supervisors/evidence_workspace.py` and `backend/app/schemas/evidence_workspace.py` add `parser_uncertainty_flags` to the evidence-workspace response. `frontend/src/api/supervisors.ts` and `frontend/src/components/EvidenceWorkspacePanel.tsx` show these limitations and list reference checks even before claim analysis completes.
- `frontend/src/pages/SupervisorPage.tsx` scrolls to the evidence panel when “Open evidence” is clicked from the assigned-submissions table.
- Added a parser regression test in `backend/app/tests/test_pdf_text_layer.py`; updated `ARCHITECTURE.md`, `docs/project-plan.md`, `MEMORY.md`, and `backend/README.md`.

## Verification

- Reconverted the current A22MJ4002 version from the original stored upload. The conversion used the text layer, omitted 113 originality-report pages, and flagged 10 selected pages without readable text; parsing found 43 citations and 44 references.
- PDF parser tests: 8 passed. Focused submission tests: 41 passed. Evidence-workspace tests: 19 passed. Frontend build succeeded.

## Remaining notes

- Evidence is incomplete where PDF pages have no readable text. The supervisor should inspect the original PDF before making a decision.
