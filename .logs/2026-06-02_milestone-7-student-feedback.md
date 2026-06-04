# 2026-06-02 Milestone 7 Student Feedback

Changed files:

- `backend/app/api/routes/students.py`
- `backend/app/main.py`
- `backend/app/db/migrations/006_student_feedback.sql`
- `backend/app/schemas/feedback.py`
- `backend/app/schemas/submissions.py`
- `backend/app/services/feedback/__init__.py`
- `backend/app/services/feedback/student.py`
- `backend/app/services/review/queue.py`
- `backend/app/services/submissions.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/feedback.ts`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-02_milestone-7-student-feedback.md`

Summary:

- Added student feedback persistence tied to students, submissions, expert decisions, and risk assessments.
- Added `GET /api/students/{id}/feedback`.
- Generated student feedback when an expert decision is recorded.
- Feedback includes decision status, constructive summary, specific flagged references/issues, evidence, and revision suggestions.
- Added `student_id` to submission detail responses so the frontend can load current-student feedback.
- Added frontend student feedback panel with issue and revision suggestion views.
- Added tests for feedback generation, issue specificity, constructive academic-authority wording, and missing-student 404.

Verification:

- Ran `uv run pytest` in `backend/`: 15 passed, 1 upstream deprecation warning from FastAPI/Starlette TestClient.
- Ran `npm run build` in `frontend/`: build passed.

Notes:

- Feedback is generated from supervisor decisions and stored verification evidence.
- The current MVP captures supervisor identity from the decision payload because authentication is not implemented yet.
