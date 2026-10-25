# Crawl match threshold correction — 2026-09-23

## Changed files

- `backend/app/services/references/submission_crawler.py`

## What changed

- Raised the crawl candidate threshold from 0.58 to 0.72.
- A weak title-overlap result is now recorded as **no candidate found**, rather than surfaced as a source suggestion.

## Verification

- Re-ran the demo crawler. The prior 59.8% match between “Completion rates and supervisory load” and an unrelated OECD data figure is no longer offered to a supervisor.
- The run now stores 24 no-candidate outcomes for the demo’s unmatched references.
- `python3 -m compileall -q backend/app`, `npm run build`, and `npm run lint` passed.
