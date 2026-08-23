# Crawl Backend Transfer Routes

Date: 2026-06-07

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/core/config.py`
- `backend/app/services/references/crawler_crossref.py`
- `backend/app/services/references/scopus.py`
- `backend/app/services/references/ieee.py`
- `backend/app/services/references/scholar.py`
- `backend/app/services/references/downloader.py`
- `backend/app/db/migrations/016_crawler_downloaded_papers.sql`
- `backend/pyproject.toml`
- `backend/uv.lock`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Transferred the desktop `~/Desktop/HITL-SVF/crawl-backend` API behavior into the main backend crawler routes.
- Added `POST /api/crawler/search`, `GET /api/crawler/doi`, `POST /api/crawler/download`, and `GET /api/crawler/downloads/list`.
- Kept existing `GET /api/crawler/academic-works` and `GET /api/crawler/academic-works/doi` compatibility routes.
- Added optional crawler settings for Scopus, IEEE Xplore, SerpAPI-backed Scholar, request timeout, user agent, and crawler download storage.
- Added local indexing for successful crawler downloads in `crawler_downloaded_papers`.
- Omitted the standalone crawler's Sci-Hub fallback and synthetic successful placeholder PDFs to preserve compliant, auditable academic verification behavior.

## Verification

- Ran `python -m compileall app`.
- Ran `uv lock`.
- Ran `uv run pytest`: 30 passed, 1 skipped.

## Notes

- Scopus, IEEE Xplore, and SerpAPI-backed Scholar use configured API keys when available and otherwise return sandbox fallback metadata for local evaluation.
- Download failures for paywalled or HTML-only responses now remain failures instead of being recorded as successful paper downloads.
