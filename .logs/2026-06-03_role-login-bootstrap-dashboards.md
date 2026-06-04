# Role Login and Bootstrap Dashboards

## Changed Files

- `backend/app/db/migrations/007_role_access.sql`
- `backend/app/schemas/auth.py`
- `backend/app/services/auth.py`
- `backend/app/api/routes/auth.py`
- `backend/app/main.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/auth.ts`
- `frontend/src/main.tsx`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added MVP role login at `POST /api/auth/login`.
- Expanded role vocabulary to `student`, `supervisor`, `admin`, `examiner`, and `programme_coordinator`.
- Added demo users for each role and explicit permission sets for workflow testing.
- Rebuilt the frontend as a Bootstrap / Material Dashboard role shell with login, dashboard, student, supervisor, admin, examiner, and coordinator pages.
- Permission-gated frontend navigation so each role sees only relevant pages.
- Preserved HITL constraints: examiner/coordinator/admin views do not make autonomous academic decisions.

## Verification

- Ran `npm run build` in `frontend/`: passed.
- Ran `uv run pytest` in `backend/`: 18 tests passed.

## Notes and Risks

- The login implementation is a demo workflow profile layer, not production authentication.
- Backend authorization enforcement is not complete yet; frontend navigation is permission-gated, and production session/password handling remains a future task.
- Bootstrap build emitted unresolved Leaflet image references from bundled dashboard CSS; the production build still completed successfully.
