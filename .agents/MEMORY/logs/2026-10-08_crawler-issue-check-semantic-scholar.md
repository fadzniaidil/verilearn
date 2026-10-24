# 2026-10-08 — Crawler: journal issue check, Semantic Scholar, clearer rejected results

## Why
Supervisors saw "0 strong matches" for unresolved references and could not tell "invented"
from "not indexed". The four test-draft references are fabricated, so no match was correct;
the screen just had nothing more to say.

## Changed files
- `backend/app/services/references/venue_check.py` (new): parses journal/volume/issue/pages,
  resolves ISSN via Crossref `/journals`, fetches the volume's works, and classifies the
  cited issue (`found_in_issue`, `pages_occupied`, `not_in_issue`, `issue_not_indexed`,
  `journal_not_found`, `lookup_failed`). Never raises.
- `backend/app/services/references/submission_crawler.py`: runs the issue check per reference
  and stores it in `evidence_json.venue_check`; adds Semantic Scholar; OpenAlex searched
  without the open-access filter.
- `backend/app/services/references/crawler_sources.py`: `SemanticScholarCrawlerService`;
  `OpenAlexCrawlerService.search(open_access_only=True)` parameter (the download route keeps
  the old behaviour).
- `backend/app/core/config.py`, `.env.example`: `SEMANTIC_SCHOLAR_BASE_URL`,
  `SEMANTIC_SCHOLAR_API_KEY`.
- `backend/app/schemas/review.py`, `backend/app/services/review/queue.py`: additive
  `venue_check` field on `ReferenceCrawlRecommendationDetail`. No migration (JSONB).
- `frontend/src/api/review.ts`, `frontend/src/components/ReviewDetailPanel.tsx`: issue-check
  note with an expandable article list; removed the "View closest result" link next to the
  search links, and linked the rejected result inline, labelled "not the cited work".
- Tests: `app/tests/test_venue_check.py` (new), `app/tests/test_crawler_sources.py`.
- `ARCHITECTURE.md`: crawler section and source table.

## Verification
- Full backend suite: 334 passed. Frontend `npm run build`, eslint, `tsc -b` clean.
- Live Crossref: a real JHEPM 43(5) article → `found_in_issue` with DOI; the fabricated
  Alvarez 43(2) 211-228 → `pages_occupied` (two real articles cover those pages).
- Re-crawled the workload demo submission and confirmed the note renders on the supervisor
  review screen.

## Risks / notes
- Keyless Semantic Scholar returned HTTP 429 on every call in testing; it contributes nothing
  until `SEMANTIC_SCHOLAR_API_KEY` (free) is set. Failure is silent by design.
- Citation parsing covers APA-style journal tails only; other styles get no issue check.
- Crossref coverage of an issue can be partial; `not_in_issue` is worded as "not found in
  the indexed issue", not as fabrication.
