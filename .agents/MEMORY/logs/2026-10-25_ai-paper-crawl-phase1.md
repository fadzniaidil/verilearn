# 2026-10-25 — AI paper crawl, phase 1 (search + AI screening)

Plan: `docs/ai-crawler-plan.md`. Owner decisions: supervisors and admins only,
topic-only seeding, `import-staged` stays a manual click.

## Changed files

- `backend/app/db/migrations/045_paper_crawl_jobs.sql`: new `paper_crawl_jobs`
  (one in-flight job per user via a partial unique index) and
  `paper_crawl_candidates` (`decision` defaults to `pending`).
- `backend/app/services/second_brain/paper_crawl/`: new package.
  - `planner.py`: CLI-provider query plan (3–6 queries). Falls back to the
    topic itself when AI is off or answers badly.
  - `search.py`: OpenAlex + Semantic Scholar + arXiv fan-out, DOI/title dedupe,
    year filter, and an open-access copy lookup through `prefer_full_text_pdf`.
    Downloads nothing.
  - `screener.py`: relevance ranking from title, abstract, venue and year, in
    batches of 20. A failed batch stays unranked.
  - `jobs.py`: job lifecycle, background execution, and restart recovery.
- `backend/app/services/references/crawler_sources.py`: OpenAlex, Semantic
  Scholar and arXiv results now carry `abstract`. OpenAlex's inverted index is
  rebuilt by `_openalex_abstract`.
- `backend/app/api/routes/second_brain.py`: `POST|GET /api/second-brain/crawl-jobs`
  and `GET /api/second-brain/crawl-jobs/{id}`, staff only.
- `backend/app/schemas/second_brain_ledger.py`: `PaperCrawlRequest`, `PaperCrawlJob`,
  `PaperCrawlJobDetail`, `PaperCrawlCandidate`, `PaperCrawlJobList`.
- `backend/app/main.py`: `recover_interrupted_crawl_jobs()` at startup.
- Tests:
  - `backend/app/tests/test_paper_crawl.py` (new).
  - `test_route_authorization.py`: anonymous and student probes for the new
    routes.
- Docs: `ARCHITECTURE.md`, `CLAUDE.md` API table, plan status.

## Verification

- Targeted tests pass: `test_paper_crawl.py`, `test_route_authorization.py`,
  `test_crawler_sources.py` (73 passed).
- Live run as the demo supervisor, topic "detecting hallucinated citations in
  AI-generated academic writing", 2019+:
  - The job reached `ready`.
  - 18 candidates, 16 with a legal open-access PDF URL.
  - Both AI steps reported `ai_failed` and degraded as designed. The cause was
    the host's Claude CLI being signed out ("OAuth session expired"), not this
    code.

## Risks / notes

- AI ranking was not exercised live because the CLI was signed out. Re-run once
  it is signed in again.
- No frontend yet. Phases 2–3 (approve, download, stage as `ai_crawl`, manual
  import) are not built.
