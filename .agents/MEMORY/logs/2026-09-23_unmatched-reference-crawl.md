# Unmatched reference crawl suggestions

## Changed files

- `backend/app/db/migrations/038_reference_crawl_recommendations.sql`
- `backend/app/services/references/submission_crawler.py`
- `backend/app/services/auto_verification.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/schemas/review.py`
- `backend/app/services/review/queue.py`
- `frontend/src/api/review.ts`
- `frontend/src/components/ReviewDetailPanel.tsx`
- `ARCHITECTURE.md`
- `docs/project-plan.md`

## What changed

- Automatic verification now searches Crossref and OpenAlex for public metadata candidates when the submitted reference is not confirmed by Crossref.
- Candidate and no-candidate outcomes are stored in `reference_crawl_recommendations` with source provenance and title similarity.
- Supervisor evidence records show crawl suggestions and explicitly state that candidate results require human review before any project-library or externally managed Second Brain addition.

## Verification

- Applied migration `038_reference_crawl_recommendations.sql` to the local database.
- Ran `python3 -m compileall -q app` with the backend source check.
- Ran `npm run build` and `npm run lint` in `frontend/`.

## Notes

The crawler stores metadata candidates only. It does not download sources, alter the student reference, or write directly to the externally owned Second Brain vault.
