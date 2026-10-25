# 2026-10-08 — Second Brain stage 3: vault import of staged papers

## Decision
User chose `result.json` hand-back (vault tooling never touches VERILEARN's database).
Defaults taken without an explicit answer: import every lawful OA copy (arXiv included,
licence recorded as "not stated"), run manually.

## Changed files — second-brain repo (research_project/second-brain)
- `paper_process/vault_manager.py`: `import-staged <dir> [--dry-run]`. Per manifest: verify
  sha256 and `%PDF`, skip a DOI already in `vault/wiki/Papers`, copy to
  `paper_process/paper_pdf/verilearn/`, Docling-convert to `paper_process/paper_md/verilearn/`
  with the approved title/DOI/year/licence/source as a header, `run_ingest` (sync + validate),
  write `<id>.result.json`. Finished results are skipped on re-run; `failed` is retried.
- `tests/test_vault_manager_import_staged.py` (5 tests), `README.md`.
- The user's own uncommitted changes in that repo (`.obsidian/workspace.json`, one Query note)
  were not touched.

## Changed files — this repo
- `backend/app/db/migrations/040_second_brain_import_results.sql`.
- `backend/app/services/second_brain/staging.py`: manifest gains `year`; `sync_import_results`.
- `backend/app/services/review/queue.py`: sync before reading crawl recommendations.
- `backend/app/schemas/review.py`, `frontend/src/api/review.ts`,
  `frontend/src/components/ReviewDetailPanel.tsx`: import result on the staging control.
- Tests: `app/tests/test_second_brain_staging.py`. `ARCHITECTURE.md`.

## Verification
- Vault unit tests: 23 pass. VERILEARN staging tests: 6 pass; full suite run after.
- Real Docling run on a scratchpad COPY of the vault with the staged Vaswani paper: imported,
  paper note created, validator 0 errors / 2 warnings, `result.json` written. The real vault
  was not modified.

## Risks / notes
- The Vaswani paper was staged before manifests carried `year`; the copy run inferred 2014
  from the PDF body. New manifests carry the year; the vault now warns when it is missing.
- `build_paper_note` hard-codes `topic/malware-detection` (the vault's own research focus), so
  student-cited papers from other fields get that topic tag. Pre-existing vault behaviour.
- Sync runs inside the review-detail GET (a write on a read path), by design so the vault needs
  no database access.
