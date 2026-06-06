# 2026-06-07 Cron Crawler Job API

## Changed Files

- `backend/app/db/migrations/014_crawler_jobs.sql`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/job_crawler.py`
- `backend/app/api/routes/crawler.py`
- `backend/app/main.py`
- `backend/app/services/references/__init__.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-07_cron-crawler-job-api.md`

## What Changed

- Added cron-friendly crawler job API:
  - `POST /api/crawler/jobs`
  - `GET /api/crawler/jobs/{job_id}`
  - `GET /api/crawler/artifacts/{artifact_id}/markdown`
- Added crawler persistence tables for jobs, items, per-source results, and downloadable artifacts.
- Implemented metadata crawling, source search, similarity matching, and existence validation for Crossref / DOI.
- Added explicit `not_configured` source results for Scopus, IEEE Xplore, ACM Digital Library, and Google Scholar until compliant API credentials and usage rules are configured.
- Added optional open-PDF download and Markdown conversion for crawler artifacts.
- Kept all crawler items pending human review by default.
- Documented that crawler downloads must not bypass paywalls or scrape prohibited sources.

## Verification

- Ran `uv run python -m app.db.migrate` from `backend/`.
- Ran `uv run pytest` from `backend/`: 26 passed, 1 skipped, 1 warning.

## Notes

- PDF conversion depends on the optional `document-conversion` extra because PDFs are converted through Docling.
- The cron API is synchronous for the current MVP. A queue/worker should be added before running large scheduled crawl batches.
- Non-Crossref sources need concrete API credentials, rate-limit handling, source terms, and privacy documentation before being enabled.
