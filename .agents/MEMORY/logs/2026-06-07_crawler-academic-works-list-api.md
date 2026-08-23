# 2026-06-07 Crawler Academic Works List API

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/job_crawler.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added `GET /api/crawler/works` to list academic works from crawler metadata.
- The endpoint accepts `query`, `document_type`, `limit`, and optional `sources`.
- Supported document type filters are `any`, `paper`, and `thesis`.
- Crossref results now include a UI-facing `document_type` and the raw Crossref `work_type`.
- Source query parameters can be supplied as repeated values or comma-separated labels such as `Crossref,Google Scholar`.

## Verification

- Added regression coverage for listing paper and thesis results through the crawler works endpoint.
- Ran focused crawler tests successfully.

## Risks and Notes

- Work type classification is conservative and Crossref-first for the MVP.
- Thesis listing depends on Crossref records with the `dissertation` work type.
- Non-Crossref sources remain visible but `not_configured` until compliant source APIs are implemented.
