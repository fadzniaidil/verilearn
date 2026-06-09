Changed files:
- `backend/app/services/references/crawler_repository.py`

What changed:
- Fixed PostgreSQL parameter typing in crawler paper insert/update SQL by explicitly casting the downloaded-file presence parameter to `text`.
- This resolves `psycopg.errors.IndeterminateDatatype: could not determine data type of parameter $16` during `POST /api/v1/crawl/download`.

Verification performed:
- `python -m compileall app`
- `uv run pytest` (24 passed, 1 skipped)

Remaining risks or notes:
- The existing test suite does not currently exercise a live crawler download insert path against PostgreSQL.
