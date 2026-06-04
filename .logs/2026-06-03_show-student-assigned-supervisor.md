# Show Student Assigned Supervisor

## Changed Files

- `backend/app/schemas/students.py`
- `backend/app/services/students.py`
- `backend/app/api/routes/students.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/students.ts`
- `frontend/src/App.tsx`
- `frontend/src/index.css`

## Summary

- Added `GET /api/students/{student_id}/supervisors`.
- The endpoint returns active supervisor assignments for a student.
- The student page now loads assigned supervisors after login.
- The first active assigned supervisor pre-fills the supervisor name and email fields.
- Added a visible `Assigned Supervisor` card on the student page.
- Added regression coverage for reading a student's assigned supervisors.

## Verification

- Ran `uv run pytest` in `backend/`: 22 tests passed.
- Ran `npm run build` in `frontend/`: passed.
- Verified live `GET /api/students/demo-student-user/supervisors` returns Demo Supervisor.

## Notes

- Admin assignment already existed, but the student page did not previously fetch or render that assignment.
- If a browser tab was opened before this change, refresh the page after the Vite update so the student page loads the new assignment panel.
