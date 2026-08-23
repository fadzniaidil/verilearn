# Remove Backend Frontend Crawler Artifacts

## Changed Files

- `backend/app/api/routes/__pycache__/`
- `backend/app/schemas/__pycache__/`
- `backend/app/services/references/__pycache__/`
- `backend/storage/crawler-downloads/`

## Summary

- Removed compiled backend cache artifacts and local storage directories that still carried crawler-related names after the source-level removal.
- Re-ran a strict backend/frontend search for crawler, crawl, crawer, and related route/source terms.

## Verification

- `rg` found no crawler/crawl/crawer references in `backend` or `frontend` active files.
- `find` found no crawler/crawl/crawer filenames in `backend` or `frontend`.
- Ran `uv run pytest -q` in `backend`: 24 passed, 1 skipped.
- Ran `npm run build` in `frontend`: passed.

## Notes

- Git still reports deleted tracked crawler files until the deletion is committed.
