# Second-Brain Paper Content Ingestion

## Changed files

- `backend/app/db/migrations/022_research_library_content.sql`
- `backend/app/core/config.py`
- `backend/app/schemas/research_library.py`
- `backend/app/services/second_brain/content_ingestion.py`
- `backend/app/services/second_brain/research_library.py`
- `backend/app/services/second_brain/__init__.py`
- `backend/app/api/routes/admin.py`
- `backend/app/tests/test_submissions.py`
- `backend/storage/second-brain/README.md`
- `frontend/src/api/admin.ts`
- `frontend/src/pages/AdminPage.tsx`
- `frontend/src/App.tsx`
- `.env.example`
- `.gitignore`
- `docker-compose.yml`
- `ARCHITECTURE.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

Extended admin research-library ingestion to copy the actual locally downloaded crawler PDF
into HITL-SVF's own second-brain storage and generate a versioned Markdown review artifact.
The source is validated and contained beneath crawler storage, copied atomically, hashed with
SHA-256, and retained as the audit source. Each conversion attempt is immutable and records
the acting admin, parser engine, warnings, status, and bounded error details.

The admin page shows metadata-only, completed, and failed extraction states; supports retrying
content ingestion; and can open successful Markdown through an authenticated endpoint.

## Verification

- Local PDF to project second-brain source copy and Markdown conversion integration test passed.
- Admin authentication and metadata-ingestion regression test passed.
- Targeted Ruff checks passed.
- Frontend TypeScript and Vite production build passed.
- Full backend regression suite, Docker Compose configuration, and diff checks recorded after final pass.

## Remaining risks

- Production PDF conversion should run in an isolated worker with CPU, memory, time, page-count,
  and output-size limits. The current synchronous service catches conversion failure but does
  not provide process isolation.
- The upstream crawler download route still needs authentication, SSRF/redirect protection,
  streamed size limits, stronger PDF validation, quarantine, and malware scanning.
- Extracted Markdown is unreviewed. Paper claim/concept/method/dataset extraction and human
  approval controls remain future work.
