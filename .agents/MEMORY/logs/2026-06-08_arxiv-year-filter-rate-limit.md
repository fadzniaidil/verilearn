# arXiv Year Filter and Rate Limit Handling

## Changed Files

- `backend/app/services/references/academic_crawler.py`
- `backend/app/tests/test_submissions.py`
- `docs/crawler-routes-plan.md`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Updated arXiv academic works search so `year_from` and `year_to` are pushed into the arXiv API query as `submittedDate` ranges.
- Changed queryless arXiv year-filtered requests so they no longer page through unrelated recent records before local filtering.
- Added throttling between arXiv paged source requests to reduce HTTP 429 rate-limit responses.
- Added explicit HTTP 429 handling that returns a warning telling clients to retry later or lower the page size.
- Added a regression test for the arXiv submitted-date query format.

## Verification

- Ran `python -m compileall app && uv run pytest` from `backend/`.
- Result: 32 tests passed, 1 skipped.

## Notes

- If arXiv has already rate-limited the current IP/session, live requests may continue returning HTTP 429 for a cooldown period even after the query is narrowed and page requests are throttled.
