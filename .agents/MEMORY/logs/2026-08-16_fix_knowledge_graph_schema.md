# Fix knowledge graph schema compatibility

## Summary

Fixed the thesis relationship graph endpoint returning HTTP 500 because a database had applied an early research-library schema that lacked `ingestion_status` and the source provenance table.

## Changed files

- `backend/app/db/migrations/021_reconcile_research_library_schema.sql`: additively reconciles early migration-020 databases while preserving existing records and mapping legacy review states.
- `backend/app/tests/test_submissions.py`: adds an authenticated student graph success regression.

## Verification

- Applied migration 021 to the running Docker database.
- Confirmed the affected live submission graph returns HTTP 200.
- Backend regression suite passed.

## Remaining notes

- The migration intentionally retains legacy `crawler_paper_id` and `source_db` columns because destructive cleanup is unnecessary.
