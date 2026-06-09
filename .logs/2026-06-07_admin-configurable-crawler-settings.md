# Admin Configurable Crawler Settings

Date: 2026-06-07

## Changed Files

- `backend/app/api/routes/admin.py`
- `backend/app/db/migrations/017_crawler_settings.sql`
- `backend/app/schemas/admin.py`
- `backend/app/services/admin.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/services/references/crawler_config.py`
- `backend/app/services/references/crawler_crossref.py`
- `backend/app/services/references/crossref.py`
- `backend/app/services/references/downloader.py`
- `backend/app/api/routes/crawler.py`
- `backend/README.md`
- `docs/crawler-routes-plan.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added a singleton `crawler_settings` table for runtime crawler configuration.
- Added `GET /api/admin/crawler-settings` and `PATCH /api/admin/crawler-settings`.
- Made crawler services read runtime settings from the database with environment/default fallbacks.
- Admin settings now control enabled crawler databases, default database, English-only mode, PDF download enablement, download directory, source base URLs, timeout, user agent, and optional API keys.
- API key values are accepted on update but masked in detail responses.

## Verification

- Ran `python -m compileall app`.
- Ran `uv run pytest`: 30 passed, 1 skipped.
- Ran a runtime settings smoke check; defaults resolved to Crossref/OpenAlex/DataCite/arXiv enabled, `crossref` default, English-only enabled, and PDF downloads enabled.

## Notes

- If the settings table is temporarily unavailable, crawler services fall back to backend defaults so tests and startup remain resilient.
