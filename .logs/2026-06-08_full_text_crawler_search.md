Changed files:
- `backend/app/api/routes/crawler.py`
- `backend/app/schemas/crawler.py`
- `backend/app/services/references/crawler_sources.py`
- `backend/app/services/references/pdf_downloader.py`
- `docs/project-plan.md`
- `MEMORY.md`

What changed:
- Added `full_text_only` to crawler search requests, defaulting to `true`.
- Enriched search results to prefer downloadable full-text open-access PDF URLs over abstract, DOI, or landing-page URLs.
- Converted arXiv abstract URLs to full PDF URLs in both search enrichment and download resolution.
- Used Unpaywall DOI evidence to replace DOI landing links with OA PDF links when available.

Verification performed:
- `python -m compileall app`
- `uv run pytest` (24 passed, 1 skipped)
- OpenAPI check confirmed `CrawlerSearchRequest.full_text_only` defaults to `true`.

Remaining risks or notes:
- Some valid papers only expose landing pages or abstracts; those are omitted from default search results unless `full_text_only` is set to `false`.
