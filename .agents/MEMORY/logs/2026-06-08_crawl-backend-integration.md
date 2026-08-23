Changed files:
- `backend/app/core/config.py`
- `backend/app/main.py`
- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/crawler_sources.py`
- `backend/app/services/references/crawler_repository.py`
- `backend/app/services/references/pdf_downloader.py`
- `backend/app/db/migrations/014_reference_crawler_papers.sql`

What changed:
- Integrated the standalone `crawl-backend` search, DOI lookup, and open-access PDF download workflow into the main FastAPI backend at `/api/v1/crawl`.
- Adapted crawler persistence to the project database with `reference_crawler_papers`, raw SQL, and audit events.
- Kept crawler settings in the project settings object and reused the existing backend migration flow.
- Excluded Sci-Hub and simulated fallback PDF generation so downloaded artifacts remain open-access and audit-friendly.

Verification performed:
- `python -m compileall app`
- `uv run pytest` (24 passed, 1 skipped)

Remaining risks or notes:
- External crawler results depend on third-party API availability and optional API keys.
- Google Scholar direct scraping from the donor service was not imported; SerpAPI or a sandbox fallback is used to avoid brittle scraping behavior.
