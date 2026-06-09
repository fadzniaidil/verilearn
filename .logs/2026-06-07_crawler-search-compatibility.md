# 2026-06-07 Crawler Search Compatibility

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/crossref.py`
- `backend/app/services/references/job_crawler.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Read the standalone crawler backend from `/home/fadzniaidil/Desktop/HITL-SVF/crawl-backend`.
- Added `POST /api/crawler/search` to the main FastAPI backend for Crossref-backed paper metadata search.
- Added source label normalization so payloads copied from the standalone crawler can use labels such as `IEEE Xplorer` and `Google Scholar`.
- Kept Scopus, IEEE Xplore, ACM Digital Library, and Google Scholar as explicit `not_configured` planned sources until compliant API credentials, rate limits, and usage terms are configured.
- Added Crossref `search_works` support instead of overloading one-row bibliographic lookup for search use cases.
- Did not port Sci-Hub fallback, paywall bypass logic, or generated placeholder PDFs from the standalone crawler because those conflict with the project plan's auditability and compliant open-PDF constraints.

## Verification

- Ran `uv run pytest app/tests/test_submissions.py::test_crawler_job_route_stores_reviewable_source_results app/tests/test_submissions.py::test_crawler_search_accepts_external_crawler_source_names -q`.
- Result: 2 passed, 1 Starlette/TestClient deprecation warning from the local dependency stack.

## Risks and Notes

- The new search endpoint is Crossref-first only for MVP.
- Non-Crossref connectors still need approved API access and source-specific implementation before being enabled.
