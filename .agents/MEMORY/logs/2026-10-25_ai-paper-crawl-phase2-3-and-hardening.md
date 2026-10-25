# 2026-10-25 — AI paper crawl phases 2–3, cache validation, code-splitting, CI

## Changed files

**Crawler phase 2 (approve, download, stage)**
- `backend/app/db/migrations/046_ai_crawl_staging.sql`:
  - `ai_crawl` source kind;
  - `second_brain_staging.crawl_candidate_id`;
  - `paper_crawl_candidates.staging_id` and `error`;
  - `staging` job status.
- `backend/app/services/second_brain/paper_crawl/stage.py` (new):
  - `record_decisions`: an approval with no open-access copy becomes
    `skipped_no_oa`.
  - `queue_staging`: at most 25 papers.
  - `execute_staging`: background task; per-candidate failures are kept.
  - `recover_interrupted_staging`.
- `backend/app/services/second_brain/staging.py`: `_write_staged_paper` stores
  `crawl_candidate_id`.
- `backend/app/api/routes/second_brain.py`: `POST .../crawl-jobs/{id}/decisions`
  and `POST .../crawl-jobs/{id}/stage`.
- `backend/app/schemas/second_brain_ledger.py`: decision request and result
  models; `ai_crawl` ledger source; `staging` status.
- `backend/app/main.py`: staging recovery at startup.

**Crawler phase 3 (UI)**
- `frontend/src/api/paperCrawl.ts` and
  `frontend/src/components/second-brain/PaperSearchPanel.tsx` (new), in a
  "Find papers" panel on `SecondBrainPage.tsx`:
  - topic, keywords and year range;
  - recent searches;
  - polling while running;
  - low and off-topic results hidden by default;
  - a "free copy only" filter;
  - approve, reject, and download & stage.
- Ledger source labels: `crawl` is now shown as "Reference crawl", and the new
  `ai_crawl` as "AI paper search".
- Import into the vault stays the existing manual "Import staged" run.

**Crawler quality**
- The planner (prompt `crawl-query-plan-v2`) may return up to 5
  `exclude_terms`. `search.drop_excluded` removes whole-word title matches
  before ranking, and the job records `excluded_count`.

**AI cache validation**
- `services/ai_settings.run_provider_prompt` takes an optional `validate`.
  Invalid answers are not cached, and an invalid cached answer is a miss.
- `ai_cache.store_response` now updates the stored answer on conflict.
- Callers that pass `validate`:
  - reference plausibility;
  - claim evidence;
  - Second Brain metadata check;
  - crawl planner and screener.
- The council is free text and passes none.
- Claims and plausibility keep their "invalid structured output" error message.

**Frontend bundle**
- `App.tsx` lazy-loads every workspace page and `MarkdownDocument`. The entry
  chunk went from 860 kB to 230 kB.

**CI**
- `.github/workflows/ci.yml`:
  - backend: Postgres 16 service, migrate both databases, pytest;
  - frontend: Node 26, lint, build.

**Dev environment**
- The backend had been restarted on port 8001. It was moved back to 8000,
  which is the Vite proxy's default (`VITE_API_PROXY_TARGET` overrides it).

**Docs**
- `ARCHITECTURE.md`, the `CLAUDE.md` API table, and the plan status.

## Verification

- Backend: `uv run pytest -q` → 395 passed.
- Frontend: `npm run lint` is clean; `npm run build` succeeds.
- Live, as the demo supervisor in the browser:
  - Opened the earlier search, which showed 24 results with 36 hidden.
  - Approved "GhostCite" and ran "Download & stage".
  - The candidate became `staged`.
  - The staging row was `ai_crawl` / `human_approval` with a candidate link,
    2.1 MB, and an AI metadata check of `consistent`.
  - The PDF starts with `%PDF`, and the manifest carries the topic, job id and
    AI relevance.
  - No console errors; the supervisor workspace renders after lazy-loading.
- Earlier live search: 6 AI queries, 60 candidates, 52 with an open-access
  copy, all ranked.

## Notes / risks

- "Import staged" was deliberately not run. It writes the real vault and stays
  the owner's manual step. Two papers are now waiting to import.
- The CI workflow has not run on GitHub yet; check the first run on the PR.
  Node 26 must be available on `actions/setup-node`.
- The remaining >500 kB chunk is Mermaid's diagram engine, which loads only
  when a Markdown preview opens.
- The `httpx` → `httpx2` test-client deprecation warning was left alone; it is
  a dependency migration with no functional impact today.
