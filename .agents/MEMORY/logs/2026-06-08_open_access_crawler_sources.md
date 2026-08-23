Changed files:
- `backend/app/core/config.py`
- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/crawler_sources.py`
- `backend/app/services/references/pdf_downloader.py`
- `backend/app/services/references/crawler_repository.py`
- `backend/app/db/migrations/015_reference_crawler_open_access_metadata.sql`
- `docs/project-plan.md`
- `MEMORY.md`

What changed:
- Added arXiv and OpenAlex as first-class crawler search platforms.
- Added DOI enrichment through Crossref, OpenAlex, and Unpaywall merged evidence.
- Added open-access metadata fields: `oa_status`, `license`, `landing_page_url`, and `evidence_json`.
- Updated PDF download resolution to prefer arXiv direct PDFs and Unpaywall-confirmed OA PDFs.
- Documented that Sci-Hub/access-bypass sources are out of scope for HITL-SVF.

Verification performed:
- `python -m compileall app`
- `uv run pytest` (24 passed, 1 skipped)

Remaining risks or notes:
- arXiv and OpenAlex availability depend on public service limits.
- OpenAlex/Unpaywall metadata can disagree with Crossref; conflicting evidence should remain supporting evidence for supervisor review.
