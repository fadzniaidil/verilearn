# Milestone 2 submission and upload flow

## Changed files

- `backend/app/core/config.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/services/submissions.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/submissions.ts`
- `frontend/src/components/student/CurrentSubmissionCard.tsx`
- `docs/development-plan.md`
- `ARCHITECTURE.md`
- `MEMORY.md`

## What changed

- Completed the Milestone 2 audit and documented its implemented submission and version model.
- Added explicit DOCX/PDF/TXT/Markdown validation, empty-file rejection, a configurable 50 MB
  limit, chunked writes, and cleanup of partial artifacts.
- Serialized version allocation per submission to preserve immutable, sequential versions
  during concurrent uploads.
- Converted FastAPI error payloads into readable student-facing messages and documented
  accepted file rules beside the upload field.
- Expanded integration coverage for upload audit events and rejected files.

## Verification

- Targeted Milestone 2 integration tests passed.
- Full backend suite passed.
- Frontend TypeScript/Vite production build passed.
- Frontend ESLint passed.
- Live Docker health and submission routes checked.

## Remaining risks and notes

- Files are stored on the configured local/volume filesystem for the MVP. Object storage,
  malware scanning, and production authorization remain deployment-stage work.
- Markdown conversion failure does not invalidate a successful upload; it remains recorded
  separately and can be retried, preserving the original thesis version.
