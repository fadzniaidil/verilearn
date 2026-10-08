# 2026-09-25 — Crawl suggestions: links to reach the cited paper

## Changed files

- `backend/app/services/references/submission_crawler.py` — stores
  `best_candidate_url` (the rejected closest result's public record) in
  `evidence_json`.
- `backend/app/schemas/review.py`, `backend/app/services/review/queue.py`,
  `frontend/src/api/review.ts` — additive optional `best_candidate_url`.
- `frontend/src/components/ReviewDetailPanel.tsx` — `PaperLookupLinks` per
  suggestion: "View paper" (full text, else metadata record) when a candidate
  matched; otherwise "View closest result"; always "Search Google Scholar"
  (quoted title) and "Search Crossref" (full citation). Heading no longer says
  "Crossref and OpenAlex".

## Verification

- Re-crawled workload draft: all 4 suggestions carry `best_candidate_url`
  (arXiv abs pages / Crossref search records), returned by
  `GET /api/review-queue/{id}`. Links render in the supervisor panel.
- Crawler, auto-verification and verdict tests: 34 passed; eslint, tsc clean.

## Notes

- The workload draft's references look fabricated: no index returns them, so
  "View paper" cannot appear for them — only the searches and the rejected
  closest result. That absence is itself the evidence.
- Only the reference title/citation leaves the app, and only on click.
