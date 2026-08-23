# Research Library Ingestion

## Changed files

- `backend/app/db/migrations/020_research_library.sql`
- `backend/app/schemas/research_library.py`
- `backend/app/services/second_brain/research_library.py`
- `backend/app/services/second_brain/graph.py`
- `backend/app/services/second_brain/__init__.py`
- `backend/app/api/routes/admin.py`
- `backend/app/services/auth.py`
- `backend/app/tests/test_second_brain_access.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/admin.ts`
- `frontend/src/api/secondBrain.ts`
- `frontend/src/components/second-brain/ThesisKnowledgeGraphPanel.tsx`
- `frontend/src/pages/AdminPage.tsx`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
- `ARCHITECTURE.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

Added an authenticated admin workflow that promotes an already stored crawler paper into a
curated shared research library. Canonical records retain immutable source snapshots and may
have multiple crawler sources converged by normalized DOI. Repeated ingestion of the same
crawler record is idempotent. The ingestion transaction records the authenticated admin in the
audit trail and creates deterministic exact-DOI links to existing thesis references.

Authorized thesis knowledge graphs now show a `research_paper` node after a linked reference.
New records remain unreviewed and visibly require human review. This feature does not perform
full-text extraction, AI synthesis, scoring, routing, or autonomous academic judgement.

## Verification

- Targeted Ruff checks passed.
- Research-library authorization, session, idempotency, audit, and DOI tests passed.
- Frontend TypeScript and Vite production build passed.
- Docker Compose configuration and `git diff --check` passed.

## Remaining risks and notes

- The existing crawler search/download routes predate this feature and are not yet protected by
  the new admin session dependency. The download route also requires separate SSRF, redirect,
  size, content validation, checksum, quarantine, and malware-scanning hardening before shared
  production use.
- Exact DOI links are created for references present when ingestion runs. A future parsing hook
  should link later thesis references to existing library papers.
- Human approve/reject controls, full-text extraction, paper claims, concepts, methods, datasets,
  and research-gap nodes remain later phases.
