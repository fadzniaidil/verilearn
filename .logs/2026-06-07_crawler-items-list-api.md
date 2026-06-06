# 2026-06-07 Crawler Items List API

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/job_crawler.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-07_crawler-items-list-api.md`

## What Changed

- Added `GET /api/crawler/items` to list crawled papers/research papers directly across crawler jobs.
- Added filters for `job_id`, `review_status`, `status`, and `limit`.
- Returned each crawler item with source results and artifacts so HITL review can inspect source evidence and downloaded/converted files.
- Documented the list endpoint in backend README, project plan, development plan, and memory.

## Verification

- Ran `uv run pytest` from `backend/`: 26 passed, 1 skipped, 1 warning.

## Notes

- `GET /api/crawler/jobs/{job_id}` remains the full job detail route.
- `GET /api/crawler/items` is the simpler API for frontend lists, dashboards, and HITL review queues.
