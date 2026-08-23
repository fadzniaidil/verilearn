# 2026-06-07 Crawler Reset Academic Works

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/services/references/job_crawler.py`
- `backend/app/services/references/crossref.py`
- `backend/app/services/references/__init__.py`
- `backend/app/db/migrations/014_crawler_jobs.sql`
- `backend/app/db/migrations/015_drop_crawler_jobs.sql`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`

## Summary

- Removed the previous crawler job/source/artifact API surface and deleted the `job_crawler` service.
- Replaced it with `GET /api/crawler/academic-works`, a focused academic works crawler endpoint.
- The new crawler fetches academic work metadata from Crossref for the MVP.
- Supported document filters are `any`, `research_paper`, `paper`, `thesis`, and `other`.
- Results include database, document type, source work type, DOI, title, authors, publication year, venue, publisher, landing page, open PDF URLs when exposed by the API, and warnings.
- Removed the old crawler jobs migration for fresh setups and added a forward migration to drop old job/artifact tables in existing databases.

## Verification

- Ran focused tests for research paper and thesis crawler results.

## Risks and Notes

- Crossref is the only enabled academic API for now.
- The crawler lists matching works for a query; it does not attempt to fetch every paper or thesis globally.
- The crawler must not bypass paywalls, scrape prohibited sources, or send full thesis draft content to third-party services.
