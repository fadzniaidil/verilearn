# Demo Email Domain Fix

## Changed Files

- `backend/app/db/migrations/007_role_access.sql`
- `backend/app/db/migrations/008_user_credentials.sql`
- `backend/app/db/migrations/010_demo_email_domains.sql`
- `backend/app/tests/test_submissions.py`

## Summary

- Replaced demo `@hitl-svf.test` email addresses with `@hitlsvf.edu.my`.
- Added migration `010_demo_email_domains.sql` to repair existing local demo users that already had reserved `.test` emails.
- Kept usernames and passwords unchanged.
- Fixed the submission form validation issue caused by Pydantic rejecting reserved `.test` email domains.

## Verification

- Ran `uv run pytest` in `backend/`: 21 tests passed.
- Ran `npm run build` in `frontend/`: passed.
- Verified live login returns `student@hitlsvf.edu.my`.
- Verified live submission creation with `student@hitlsvf.edu.my` and `supervisor@hitlsvf.edu.my` returns `201`.

## Notes

- Demo credentials remain the same: `student` / `Student@123`, `supervisor` / `Supervisor@123`, `admin` / `Admin@123`, `examiner` / `Examiner@123`, and `coordinator` / `Coordinator@123`.
