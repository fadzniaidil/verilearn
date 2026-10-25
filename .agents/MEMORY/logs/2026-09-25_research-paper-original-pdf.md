# 2026-09-25 — Original PDF link on Research papers

## Changed files

- `backend/app/core/config.py`, `.env.example` — `SECOND_BRAIN_PAPER_PDF_DIR`
  (blank → `<SECOND_BRAIN_VAULT_DIR>/paper_process/paper_pdf`).
- `backend/app/services/second_brain/markdown_papers.py` — `paper_pdf_root`,
  `_pdf_path` (mirrored relative path, every deduplicated variant, spaces ↔
  underscores; stays inside the root, no symlinks), `get_paper_pdf`; listing
  sets `pdf_available`.
- `backend/app/schemas/research_library.py` — additive `pdf_available: bool`.
- `backend/app/api/routes/research_library.py` — `GET
  /api/research-library/markdown-papers/{paper_id}/pdf` (admin/supervisor,
  inline `application/pdf`, 404 when no original exists).
- `frontend/src/api/markdownPapers.ts`, `frontend/src/pages/ResearchPapersPage.tsx`
  — "PDF" link per row, opens in a new tab.
- `backend/app/tests/test_paper_pdf_lookup.py` — match, no-guess, traversal.
- `ARCHITECTURE.md`, `CLAUDE.md`, `docs/project-plan.md` — route documented.

## Verification

- 110 of 113 papers resolve a PDF; the other 3 (HYDRA, BP-PSO, "A Survey of the
  Recent Trends…") have no PDF anywhere in the vault.
- Browser: 110 PDF links render; first returns 200 `application/pdf`, body
  starts `%PDF-`, `Content-Disposition: inline`.
- Lookup tests + existing markdown-paper tests pass (10); ruff and eslint clean.

## Notes

- Read-only: VERILEARN still never writes to the vault.
