# Crawler Plan Implementation

Date: 2026-06-07

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/core/config.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/services/references/downloader.py`
- `backend/README.md`
- `docs/crawler-routes-plan.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Implemented the crawler route plan while keeping the four-route surface.
- Expanded `GET /api/crawler/academic-works` to support Crossref, OpenAlex, DataCite, arXiv, and `database=all` aggregation.
- Expanded DOI lookup to support Crossref, OpenAlex, DataCite, and `database=all`.
- Kept arXiv as query/direct URL oriented because DOI lookup is not the right arXiv path.
- Hardened PDF download success to require actual PDF bytes before saving.
- Updated documentation and memory with the implemented crawler source support.

## Verification

- Ran `python -m compileall app`.
- Ran `uv run pytest`: 30 passed, 1 skipped.
- Ran a crawler source smoke check for Crossref, OpenAlex, DataCite, arXiv, and `all`; each returned results for a research-paper query.

## Notes

- CORE, Semantic Scholar, Scopus, and IEEE Xplore remain planned connectors.
- Sci-Hub remains excluded as a paywall-bypass source.
