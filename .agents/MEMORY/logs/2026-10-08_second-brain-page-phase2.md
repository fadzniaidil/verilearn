# 2026-10-08 — Second Brain management page, phase 2 (vault runs)

## Changed files
- `backend/app/db/migrations/043_vault_tool_runs.sql`: run records; partial unique index
  allows one queued/running run at a time.
- `backend/app/services/second_brain/vault_cli.py` (new): allow-listed commands
  (import-staged, audit, validate, sync), vault's own interpreter, fixed argv, minimal env
  (PATH, HOME), timeouts, background execution on its own connection, output tail (ANSI
  stripped, last 200 lines), ledger sync after import, startup recovery.
- `backend/app/core/config.py`: `SECOND_BRAIN_PYTHON`, `VAULT_IMPORT_TIMEOUT_SECONDS`,
  `VAULT_TOOL_TIMEOUT_SECONDS`.
- `backend/app/api/routes/second_brain.py`: `POST/GET /api/second-brain/runs`,
  `GET /api/second-brain/runs/{id}`. `backend/app/schemas/second_brain_ledger.py`: run models.
- `backend/app/main.py`: `recover_interrupted_vault_runs()` at startup.
- Frontend: `VaultRunsPanel` in `src/pages/SecondBrainPage.tsx` (admin sees all four
  actions, supervisor sees Import staged; polls while a run is active; reloads the ledger
  when an import finishes); `src/api/secondBrainLedger.ts`; `App.tsx` passes `isAdmin`.
- Tests: `app/tests/test_vault_cli.py` (6), route authorization probes.
- Docs: `CLAUDE.md` vault boundary rewritten (VERILEARN never writes vault files itself; may
  stage and may run the vault's own CLI from an allow-list) and route table;
  `ARCHITECTURE.md`; plan status.

## Verification
- Full backend suite and frontend lint/tsc run after the change.
- Browser as Demo Admin: clicked Validate; run went queued → succeeded with the real
  validator output (192 notes, 0 errors, 2 warnings) and was attributed to Demo Admin.
- Import staged and Sync were NOT clicked: they modify the real vault, and that is the
  user's call. The second-brain repo's git status was checked afterwards: no new changes
  beyond this session's code edits.

## Risks / notes
- Backend host must hold the vault checkout and its `.venv` (with Docling).
- A run in progress dies with the backend process; startup marks it failed.
