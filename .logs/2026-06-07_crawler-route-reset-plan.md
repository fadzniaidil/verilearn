# Crawler Route Reset Plan

Date: 2026-06-07

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/README.md`
- `docs/crawler-routes-plan.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Reset the crawler route surface to two route families:
  - Academic works: `GET /api/crawler/academic-works` and `GET /api/crawler/academic-works/doi`.
  - PDF downloads: `POST /api/crawler/pdf-downloads` and `GET /api/crawler/pdf-downloads`.
- Added `docs/crawler-routes-plan.md` to document the requested crawler direction.
- Made PDF downloads DOI-preferred while still allowing direct open source URLs.
- Documented planned academic sources including Crossref, OpenAlex, DataCite, CORE, arXiv, Semantic Scholar, Scopus, and IEEE Xplore.
- Documented the compliance boundary: no Sci-Hub or paywall-bypass implementation.

## Verification

- Ran `python -m compileall app`.
- Ran `uv run pytest`: 30 passed, 1 skipped.
- Ran a route smoke check and confirmed the mounted crawler routes are:
  - `GET /api/crawler/academic-works/doi`
  - `GET /api/crawler/academic-works`
  - `POST /api/crawler/pdf-downloads`
  - `GET /api/crawler/pdf-downloads`

## Notes

- The user requested Sci-Hub as a possible source, but this repository should not implement paywall-bypass downloading. The plan routes those cases to failed/review-worthy outcomes and focuses on open-access or otherwise lawful sources.
