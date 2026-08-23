# 2026-06-02 Milestone 8 Supervisor Analytics

Changed files:

- `backend/app/api/routes/supervisors.py`
- `backend/app/main.py`
- `backend/app/schemas/supervisors.py`
- `backend/app/schemas/submissions.py`
- `backend/app/services/supervisors/__init__.py`
- `backend/app/services/supervisors/dashboard.py`
- `backend/app/services/submissions.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/supervisors.ts`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-02_milestone-8-supervisor-analytics.md`

Summary:

- Added `GET /api/supervisors/{id}/dashboard`.
- Added supervisor dashboard schemas and service.
- Aggregated assigned submission count, pending/in-review workload, completed decisions, auto-approvals, risk trends, decision outcomes, confidence by decision outcome, common feedback issues, and expert feedback records.
- Added `supervisor_id` to submission detail responses so frontend dashboard loading can use the assigned supervisor.
- Added frontend supervisor analytics panel with metric cards, risk trends, decision outcomes, confidence outcomes, common issues, and expert feedback dataset.
- Added tests for dashboard aggregation, supervisor assignment boundaries, privacy-oriented expert dataset fields, and missing-supervisor 404.

Verification:

- Ran `uv run pytest` in `backend/`: 17 passed, 1 upstream deprecation warning from FastAPI/Starlette TestClient.
- Ran `npm run build` in `frontend/`: build passed.

Notes:

- Dashboard data is derived from stored records; no separate analytics persistence table was added for this milestone.
- The expert feedback dataset intentionally avoids student names.
