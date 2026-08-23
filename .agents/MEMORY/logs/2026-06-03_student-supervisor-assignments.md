# Student Supervisor Assignments

## Changed Files

- `backend/app/db/migrations/009_student_supervisor_assignments.sql`
- `backend/app/schemas/admin.py`
- `backend/app/services/admin.py`
- `backend/app/api/routes/admin.py`
- `backend/app/main.py`
- `backend/app/services/submissions.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/services/auth.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/admin.ts`
- `frontend/src/App.tsx`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added `student_supervisor_assignments` to store active student-supervisor relationships.
- Added admin API `POST /api/admin/student-supervisor-assignments`.
- Added admin UI form to assign a student username to a supervisor username.
- Enforced the rule that a student must have at least one active supervisor assignment before creating a submission.
- Supervisors can exist with zero assigned students.
- If a submission includes supervisor details, the system creates or reactivates the assignment.
- If a student already has an active assignment, a submission can be created without re-entering supervisor details.

## Verification

- Ran `uv run pytest` in `backend/`: 21 tests passed.
- Ran `npm run build` in `frontend/`: passed.

## Notes and Risks

- Admin assignment is not yet protected by production backend authorization; it is exposed as an MVP admin workflow endpoint.
- The database does not use a cross-row constraint to prove every student always has a supervisor. The MVP enforces the rule at submission creation and admin assignment workflows.
- Vite still reports unresolved Leaflet image references from bundled Bootstrap dashboard CSS during production build, but the build completes successfully.
