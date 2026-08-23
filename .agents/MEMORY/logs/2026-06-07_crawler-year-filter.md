# Crawler Year Filter

Date: 2026-06-07

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/services/references/crossref.py`
- `backend/README.md`
- `docs/crawler-routes-plan.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added optional `year_from` and `year_to` filters to `GET /api/crawler/academic-works`.
- Threaded year filtering through Crossref, OpenAlex, DataCite, arXiv, and `database=all`.
- Added range validation so `year_from` must be less than or equal to `year_to`.
- Kept local publication-year filtering after source API calls for consistent behavior.

## Verification

- Ran `python -m compileall app`.
- Ran `uv run pytest`: 30 passed, 1 skipped.
- Ran a smoke check for `database=all`, `year_from=2017`, and `year_to=2017`; returned only 2017 works.
- Ran a validation smoke check for an invalid year range; returned the expected `ValueError`.

## Notes

- DataCite supports exact publication-year filtering most directly; wider ranges are enforced locally after retrieval.
