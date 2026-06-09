# Crawler English-Only Focus

Date: 2026-06-07

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/services/references/crawler_crossref.py`
- `backend/app/services/references/language.py`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added an English-language focus for crawler metadata routes.
- Added `language` fields to crawler response schemas where available.
- Filtered Crossref search and academic works browsing to English metadata.
- Rejected DOI metadata routes when the source language is explicitly non-English or the title is not likely English.
- Added a conservative fallback heuristic for records without source language metadata.

## Verification

- Ran `python -m compileall app`.
- Ran `uv run pytest`: 30 passed, 1 skipped.
- Ran a direct crawler route smoke check for a Scopus fallback search result.

## Notes

- This is not full language detection. It prioritizes explicit source language codes and uses a Latin-script title heuristic only when metadata is missing.
