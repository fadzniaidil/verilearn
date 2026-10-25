# Crawl supervisor evidence details — 2026-09-23

## Changed files

- `backend/app/services/references/submission_crawler.py`
- `backend/app/services/review/queue.py`
- `backend/app/schemas/review.py`
- `frontend/src/api/review.ts`
- `frontend/src/components/ReviewDetailPanel.tsx`

## What changed

- The supervisor crawl panel now consolidates repeated bibliography entries into one research task.
- Each task includes the submitted title and citation, bibliography index, Crossref/OpenAlex sources searched, record count screened, closest rejected match and title similarity, plus a concrete next step.
- The review-detail response now includes this crawl evidence directly from the stored reference and crawler audit record.

## Verification

- Re-ran the crawler for the demo workload submission and loaded its review detail successfully.
- Verified the detail response includes the submitted citation, six screened records, and closest rejected Crossref match for each unresolved reference.
- `python3 -m compileall -q backend/app`, `npm run build`, and `npm run lint` passed.
