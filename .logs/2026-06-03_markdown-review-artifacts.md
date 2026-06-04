# Markdown Review Artifacts

## Changed Files

- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/app/db/migrations/011_thesis_markdown_artifacts.sql`
- `backend/app/services/parsing/markdown_converter.py`
- `backend/app/schemas/submissions.py`
- `backend/app/services/submissions.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added Markdown artifact fields to thesis versions: `markdown_path`, `markdown_status`, and `markdown_error`.
- Upload now attempts to convert DOCX, PDF, TXT, and basic text-like files into `.md` review copies.
- Added `pypdf` for PDF text extraction.
- Added `GET /api/submissions/{submission_id}/versions/{version_id}/markdown` to read a Markdown review copy.
- Added `POST /api/submissions/{submission_id}/versions/{version_id}/markdown` to generate or regenerate Markdown for existing versions.
- Student submission status now shows Markdown conversion status per version.
- Students can open converted versions with `Review MD` or convert old/pending versions with `Generate MD`.
- Documented future second-brain / Karpathy-style LLM wiki integration over Markdown artifacts.

## Verification

- Ran `uv run pytest` in `backend/`: 25 tests passed.
- Ran `npm run build` in `frontend/`: passed.
- Verified live conversion of existing `revise2.pdf` returned `200` and produced `66ec72ba-75de-459a-a704-67730d6576e4_revise2.md`.
- Verified live Markdown fetch returned extracted PDF text.

## Notes and Risks

- Markdown artifacts are review copies; the original upload remains the audit source.
- PDF text extraction quality depends on the PDF. Scanned/image-only PDFs may produce empty or partial Markdown and conversion notes.
- Full semantic chunking, wiki linking, retrieval indexing, and LLM second-brain behavior are future work.
- Vite still reports unresolved Leaflet image references from bundled Bootstrap dashboard CSS during production build, but the build completes successfully.
