# 2026-06-07 AI Reference Crawler Module

## Changed Files

- `backend/app/services/references/crawler.py`
- `backend/app/services/references/verification.py`
- `backend/app/db/migrations/013_reference_crawler_evidence.sql`
- `backend/app/schemas/analysis.py`
- `backend/app/services/parsing/documents.py`
- `backend/app/services/review/queue.py`
- `backend/app/tests/test_submissions.py`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-07_ai-reference-crawler-module.md`

## What Changed

- Added an MVP AI Reference Crawler service that uses Crossref / DOI lookup as the active source.
- Preserved planned crawler sources from the project plan: Scopus, IEEE Xplore, ACM Digital Library, and Google Scholar are represented as disabled sources until API access and usage rules are configured.
- Added `reference_verifications.evidence_json` to store crawler audit evidence.
- Stored searched sources, disabled sources, indexed sources, source results, and DOI/title/author/year match features per verification.
- Refactored reference verification to use crawler results while keeping existing verification statuses and response fields compatible.
- Exposed crawler evidence through analysis and review queue responses.
- Updated project docs and memory to reflect the Crossref-first crawler implementation.

## Verification

- Ran `uv run python -m app.db.migrate` from `backend/`.
- Verified local Postgres recorded `013_reference_crawler_evidence.sql`.
- Verified `reference_verifications.evidence_json` exists as `jsonb`.
- Ran `uv run pytest`: 24 passed, 1 skipped, 1 warning.

## Notes

- The crawler remains HITL-safe: missing, failed, conflicting, and low-confidence results remain review-worthy.
- Non-Crossref sources are not queried yet. They should only be enabled after API credentials, rate limits, source terms, and privacy implications are documented.
