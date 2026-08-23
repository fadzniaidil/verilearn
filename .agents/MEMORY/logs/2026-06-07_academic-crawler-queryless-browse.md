# 2026-06-07 Academic Crawler Queryless Browse

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/services/references/crossref.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`

## Summary

- Made `query` optional for `GET /api/crawler/academic-works`.
- When `query` is omitted, the crawler browses recent Crossref works by document type.
- Added Crossref list/browse support with recent published sorting.
- Added queryless browse tests for research papers and theses.

## Verification

- Ran focused academic crawler tests successfully.

## Risks and Notes

- Crossref is still the only enabled academic database for the MVP.
- Queryless browse returns recent indexed works, not every research paper or thesis globally.
