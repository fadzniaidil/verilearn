# Reference crawl flow test — 2026-09-23

## Changed files

- `backend/app/services/references/submission_crawler.py`

## What changed

- Reused Crossref/OpenAlex search responses for repeated unresolved bibliography entries in a single submission run, while retaining one audited recommendation per stored reference.
- Recorded the real number of public metadata candidates inspected in each recommendation's evidence JSON.

## Verification

- Ran the crawler against the demo submission **Supervisor Workload Modelling in Postgraduate Programmes**.
- The run recorded 24 persisted recommendations: 6 public-metadata candidate matches and 18 no-candidate outcomes.
- Loaded the same submission through `get_review_queue_detail`; the supervisor payload returned all 24 crawl recommendations.
- `python3 -m compileall -q backend/app`, `npm run build`, and `npm run lint` passed.

## Notes

- The demo version contains repeated extracted reference rows. Search-result reuse prevents duplicate external requests while preserving the review audit trail for every row.
