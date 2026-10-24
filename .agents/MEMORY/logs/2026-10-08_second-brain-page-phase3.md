# 2026-10-08 — Second Brain management page, phase 3 (AI metadata check)

## Decision
User chose to install Docling into VERILEARN (for pypdfium2) rather than add pypdf or call
the vault's interpreter.

## Changed files
- `backend/pyproject.toml`, `backend/uv.lock`: `document-conversion` extra pins
  `torch==2.2.2` and `numpy<2` for macOS x86_64 only (torch has no newer Intel-mac wheels;
  the vault venv runs the same pair). Installed with `uv sync --extra document-conversion`.
- `backend/app/db/migrations/044_second_brain_ai_check.sql`.
- `backend/app/services/second_brain/ai_check.py` (new): first 3 pages via pypdfium2,
  structured verdict through `run_provider_prompt` (cached), `unavailable` when it cannot
  run, audit event per check, background entry point.
- Routes: AI check scheduled after `POST /api/second-brain/uploads` and after crawl staging
  in `api/routes/submissions.py`; new `POST /api/second-brain/staging/{id}/ai-check`.
- `staging.py` selects return `ai_check_status`; ledger carries `ai_check_status` /
  `ai_check`; a staged `mismatch` counts as needing attention.
- Frontend: AI badge under "Reviewed by", AI detail and "Run AI check again" in the row.
- Tests: `app/tests/test_second_brain_ai_check.py` (5).
- Docs: `ARCHITECTURE.md`, `CLAUDE.md` (route table, Docling note), plan status.

## Verification
- Real check on the staged Vaswani PDF (claude_cli, claude-sonnet-5): consistent, 0.97, with
  reasons naming the title and arXiv id.
- Same PDF with BERT's title/DOI/year claimed (not persisted): mismatch, 0.98.
- Browser as Demo Supervisor: ledger row shows "AI · matches" and the reasons.
- `uv run` keeps the extra installed (checked after the test run).
- Full backend suite and frontend lint/tsc run after the change.

## Notes
- `uv sync` without `--extra document-conversion` removes Docling again.
