# Academic Works Limit 1000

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

- Raised `GET /api/crawler/academic-works` limit validation from 50 to 1000.
- Raised the backend service clamp to 1000.
- Raised Crossref row requests to support up to 1000.
- Added chunked pagination for OpenAlex and DataCite.
- Added paged arXiv fetching up to the 1000 service cap.

## Verification

- Ran `python -m compileall app && uv run pytest`: 30 passed, 1 skipped.
- Ran a smoke check with `limit=75` against Crossref; returned 75 works.

## Notes

- Upstream APIs may still apply their own rate limits or result availability constraints.
