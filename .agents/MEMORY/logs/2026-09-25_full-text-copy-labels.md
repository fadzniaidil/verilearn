# 2026-09-25 — Label author-uploaded / preprint full-text copies

## Changed files

- `backend/app/services/references/crawler_sources.py` —
  `classify_full_text_copy(url)`: ResearchGate / Academia.edu →
  `author_uploaded`; arXiv, bioRxiv, medRxiv, SSRN, OSF → `preprint`; anything
  else → `other` ("version not confirmed"). Exact host or subdomain match only.
  Google Scholar (SerpAPI) results now carry that label, keep the result page as
  `landing_page_url`, parse year from the summary (was a fabricated 2024
  default), and send an empty DOI (was an unset field).
- `backend/app/services/references/submission_crawler.py` — accepted candidates
  with a full-text link store `candidate_full_text_url`, `candidate_copy_kind`,
  `candidate_copy_label` in `evidence_json` (no migration).
- `backend/app/schemas/review.py`, `backend/app/services/review/queue.py`,
  `frontend/src/api/review.ts` — three additive optional fields on
  `ReferenceCrawlRecommendationDetail`.
- `frontend/src/components/ReviewDetailPanel.tsx` — "Open full text" with the
  label (author-uploaded in caution colour); stale "Crossref + OpenAlex" caption
  now "Public indexes".
- `backend/app/tests/test_crawler_sources.py` — host classification, lookalike
  host, Scholar mapping (label, no invented year).

## Decision

ResearchGate is not crawled directly: no public API, ToS forbids scraping,
bot-protected. Its uploads reach supervisors only through Google Scholar
(SerpAPI) links, labelled as author-uploaded.

## Verification

- `uv run pytest` 326 passed; ruff, eslint, tsc clean.
- Not verified live: needs `SERPAPI_API_KEY`.
