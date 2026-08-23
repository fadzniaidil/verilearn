# Persisted Submission Lists

## Changed Files

- `backend/app/schemas/submissions.py`
- `backend/app/services/submissions.py`
- `backend/app/api/routes/students.py`
- `backend/app/api/routes/supervisors.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/students.ts`
- `frontend/src/api/supervisors.ts`
- `frontend/src/App.tsx`
- `frontend/src/index.css`

## Summary

- Added `GET /api/students/{student_id}/submissions`.
- Added `GET /api/supervisors/{supervisor_id}/submissions`.
- Student login now loads persisted submissions from the backend and selects the latest one.
- Student page now shows a `My Submissions` list so relogged students can see prior submissions and uploaded versions.
- Supervisor login now loads assigned submissions from the backend.
- Supervisor page now shows `Assigned Submissions`, separate from the risk review queue.
- This clarifies that newly uploaded submissions appear for supervisors immediately, while the review queue still only contains submissions after analysis/scoring routes them to HITL review.

## Verification

- Ran `uv run pytest` in `backend/`: 22 tests passed.
- Ran `npm run build` in `frontend/`: passed.
- Verified live student submissions endpoint returns the uploaded `test` submission.
- Verified live supervisor submissions endpoint returns the same uploaded `test` submission.

## Notes

- The supervisor review queue remains for routed risk cases only. Plain uploaded submissions now appear in the new assigned submissions list.
- If the browser tab was already open, refresh the page so Vite serves the updated frontend bundle.
