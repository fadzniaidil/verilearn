# 2026-10-08 — Second Brain management page, phase 1 (ledger + upload)

Plan: `docs/second-brain-management-plan.md` (decisions agreed with the user).

## Changed files
- Migrations: `041_second_brain_ledger.sql` (DOI / submission / reference / source URL optional;
  `source_kind`, `review_kind`, `original_filename`, `year`; unique sha256),
  `042_second_brain_navigation.sql` (sidebar item, supervisor + admin).
- `backend/app/services/second_brain/staging.py`: shared `_write_staged_paper`;
  `stage_uploaded_pdf`; crawl staging now records `year`.
- `backend/app/services/second_brain/ledger.py` (new), `backend/app/schemas/second_brain_ledger.py`
  (new), `backend/app/api/routes/second_brain.py` (new), registered in `app/main.py`.
- `backend/app/schemas/navigation.py`: `second-brain` added to implemented page keys.
- `backend/app/schemas/review.py`: staging DOI optional.
- Frontend: `src/pages/SecondBrainPage.tsx` (new), `src/api/secondBrainLedger.ts` (new),
  `src/App.tsx`, `src/types/index.ts`.
- second-brain repo: `vault_manager.py` import accepts manifests without a DOI; 1 new test.
- Tests: staging (upload dedupe, ledger merge), route authorization (staff only).
- Docs: `ARCHITECTURE.md`, `CLAUDE.md` route table, plan status.

## Verification
- Backend suite run at the end of the change; vault tests 27 pass; frontend lint + tsc clean.
- Browser (separate tab, local app): page loads from the sidebar, tiles show vault attached /
  120 papers / 1 staged; ledger shows the Vaswani crawl row (approved by Demo Supervisor,
  cited in the demo submission) and 120 pre-existing notes ("Not recorded").
- Upload was exercised by service tests only, not in the browser, to avoid staging a junk PDF
  that a later real `import-staged` run would put into the vault.

## Incident during the change
- Migration 042 inserted a nav item whose page key the navigation schema did not allow, so
  `GET /api/navigation/items` returned 500 for every user until `second-brain` was added to the
  allow-list. Fixed in the same change; signed-in sessions need to sign in again to reload
  the menu.

## Local data
- Set `year = 2017` on the existing Vaswani staging row (created before the column existed).
