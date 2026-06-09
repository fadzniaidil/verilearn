# Academic Works Pagination

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/crossref.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/tests/test_submissions.py`
- `docs/crawler-routes-plan.md`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added `offset` pagination to `GET /api/crawler/academic-works`.
- Kept `limit` bounded to 1000 per page instead of allowing one unlimited response.
- Added `has_more` and `next_offset` response fields so clients can continue fetching pages until the source result set is exhausted.
- Passed pagination into Crossref, OpenAlex, DataCite, arXiv, and `database=all` aggregation paths.
- Adjusted DataCite paging so offsets are counted after local filters.
- Added a backend regression test for academic works pagination metadata.

## Verification

- Ran `python -m compileall app && uv run pytest` from `backend/`.
- Result: 31 tests passed, 1 skipped.
- Ran a direct Crossref smoke call for `fetch_academic_works(..., limit=5, offset=5)`.
- Result included `has_more=True` and `next_offset=10`.

## Notes

- Pagination is the supported way to crawl large result sets. The API should not return an unlimited single response because source APIs, memory usage, and request time need bounded behavior.
