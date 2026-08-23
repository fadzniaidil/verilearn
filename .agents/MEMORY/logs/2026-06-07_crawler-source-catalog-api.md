# 2026-06-07 Crawler Source Catalog API

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/job_crawler.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added `GET /api/crawler/sources` to list the crawler academic source catalog.
- The catalog returns source IDs, user-facing labels, enabled status, status strings, supported actions, and setup notes.
- Crossref and DOI resolver are listed as enabled MVP sources.
- Scopus, IEEE Xplore, ACM Digital Library, and Google Scholar remain visible but disabled as `not_configured` planned sources.

## Verification

- Added a regression test for the source catalog response shape and source ordering.

## Risks and Notes

- The source catalog is static for now. It can later read connector configuration once non-Crossref academic source APIs are implemented.
