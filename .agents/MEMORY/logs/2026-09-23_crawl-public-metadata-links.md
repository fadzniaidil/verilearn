# Crawl public metadata links — 2026-09-23

## Changed files

- `backend/app/services/references/submission_crawler.py`
- `frontend/src/components/ReviewDetailPanel.tsx`

## What changed

- Crawl suggestions now link to a browsable public metadata record instead of a direct PDF or publisher download.
- Crossref candidates open a Crossref search record by DOI or title. Other sources retain their supplied landing-page record.
- Renamed the supervisor action to **View public metadata record**.

## Verification

- Re-ran the demo submission crawler and confirmed a Crossref candidate now stores `https://search.crossref.org/?q=...`, not the DOI redirect that downloaded an Excel file.
- `python3 -m compileall -q backend/app`, `npm run build`, and `npm run lint` passed.
