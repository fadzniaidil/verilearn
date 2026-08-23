# 2026-06-02 Milestone 6 HITL Review

Changed files:

- `backend/app/api/routes/review_queue.py`
- `backend/app/main.py`
- `backend/app/db/migrations/005_hil_review.sql`
- `backend/app/schemas/review.py`
- `backend/app/services/review/__init__.py`
- `backend/app/services/review/queue.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/review.ts`
- `frontend/src/App.tsx`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-02_milestone-6-hitl-review.md`

Summary:

- Added supervisor review queue endpoints.
- Added expert decision persistence for approve, reject, and revision required outcomes.
- Added validation requiring comments for rejection or revision-required decisions.
- Added audit events for expert decisions.
- Added review detail responses with submission context, parsed citations/references, latest Crossref evidence, rubric score, risk assessment, and decisions.
- Added frontend supervisor review queue, detail panel, evidence display, and decision form.
- Added tests for queue listing, review detail evidence, decision validation, decision persistence, queue status updates, submission status updates, and audit logging.

Verification:

- Ran `uv run pytest` in `backend/`: 13 passed, 1 upstream deprecation warning from FastAPI/Starlette TestClient.
- Ran `npm run build` in `frontend/`: build passed.

Notes:

- Authentication is still not implemented; supervisor identity is captured from the decision payload for MVP auditability.
- The queue currently lists pending and in-review items; decided items remain accessible by direct detail endpoint.
