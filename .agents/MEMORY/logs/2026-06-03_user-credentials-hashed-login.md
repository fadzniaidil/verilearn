# User Credentials and Hashed Login

## Changed Files

- `backend/app/db/migrations/008_user_credentials.sql`
- `backend/app/schemas/auth.py`
- `backend/app/services/auth.py`
- `backend/app/api/routes/auth.py`
- `backend/app/services/submissions.py`
- `backend/app/services/review/queue.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/auth.ts`
- `frontend/src/App.tsx`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Added `username` and `password_hash` to `users`.
- Seeded demo users for `student`, `supervisor`, `admin`, `examiner`, and `programme_coordinator`.
- Changed login to authenticate by username/password instead of role-only login.
- Added PBKDF2-SHA256 password verification with constant-time digest comparison.
- Updated user creation paths so submission-created users and decision-created supervisors receive an email-based username and a disabled placeholder password hash.
- Updated the frontend login page to use username/password with demo role shortcuts.

## Demo Credentials

These are for local MVP workflow testing only. They are not stored as raw passwords in the database.

| Role | Username | Password |
| --- | --- | --- |
| Student | `student` | `Student@123` |
| Supervisor | `supervisor` | `Supervisor@123` |
| Admin | `admin` | `Admin@123` |
| Examiner | `examiner` | `Examiner@123` |
| Programme Coordinator | `coordinator` | `Coordinator@123` |

## Verification

- Ran `uv run pytest` in `backend/`: 19 tests passed.
- Ran `npm run build` in `frontend/`: passed.

## Notes and Risks

- Raw passwords are intentionally not saved in the database, even for debugging.
- This is still MVP authentication: production session management, password reset, lockout/rate limiting, and backend authorization enforcement remain future work.
- Vite still reports unresolved Leaflet image references from bundled Bootstrap dashboard CSS during production build, but the build completes successfully.
