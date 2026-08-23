# 2026-06-07 AI Reference Crawler API Route

## Changed Files

- `backend/app/api/routes/submissions.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-07_ai-reference-crawler-api-route.md`

## What Changed

- Added explicit backend crawler endpoint `POST /api/submissions/{id}/crawl-references`.
- Kept `POST /api/submissions/{id}/verify-references` as a compatibility alias.
- Added a backend test that confirms the crawler endpoint returns `evidence_json` with module name, searched sources, target sources, and disabled planned sources.
- Documented the crawler API in backend README, project plan, development plan, and memory.

## Verification

- Ran `uv run pytest` from `backend/`: 25 passed, 1 skipped, 1 warning.

## Notes

- The new endpoint uses the existing Crossref-first `AIReferenceCrawler` service and returns the same `ReferenceVerificationBatch` schema as the compatibility route.
- Non-Crossref sources remain planned but disabled until API access, rate limits, source terms, and privacy implications are documented.
