# Reserved Demo Email Rewrite

## Changed Files

- `backend/app/schemas/email.py`
- `backend/app/schemas/submissions.py`
- `backend/app/schemas/review.py`
- `backend/app/tests/test_submissions.py`

## Summary

- Added a schema-level compatibility rewrite for old reserved demo email addresses.
- `student@hitl-svf.test` is rewritten to `student@hitlsvf.edu.my`.
- `supervisor@hitl-svf.test` is rewritten to `supervisor@hitlsvf.edu.my`.
- Other demo role emails are also covered by the shared rewrite helper.
- This fixes stale frontend form state or old copied demo values without weakening normal email validation.

## Verification

- Ran `uv run pytest` in `backend/`: 22 tests passed.
- Ran `npm run build` in `frontend/`: passed.
- Verified live submission creation with `student@hitl-svf.test` and `supervisor@hitl-svf.test` returns `201` and stores the corrected `@hitlsvf.edu.my` emails.

## Notes

- The preferred demo emails remain `@hitlsvf.edu.my`.
- The rewrite exists only for known old demo addresses, not arbitrary reserved domains.
