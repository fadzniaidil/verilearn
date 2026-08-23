# Project-native Second Brain Graph

## Changed files

- `backend/app/schemas/second_brain.py`
- `backend/app/services/second_brain/`
- `backend/app/api/dependencies.py`
- `backend/app/api/routes/auth.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/services/auth.py`
- `backend/app/core/config.py`
- `backend/app/tests/test_second_brain_access.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/secondBrain.ts`
- `frontend/src/components/second-brain/ThesisKnowledgeGraphPanel.tsx`
- `frontend/src/pages/StudentPage.tsx`
- `frontend/src/pages/SupervisorPage.tsx`
- `frontend/src/pages/ExaminerPage.tsx`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
- `.env.example`
- `docker-compose.yml`
- `ARCHITECTURE.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

Added a project-native second brain that derives a visual, accessible relationship graph for
the current thesis version. Nodes cover the thesis, version, claims, citations, bibliography
references, and latest verification evidence. Stored evidence produces the edges; missing
relationships are not guessed. The feature is read-only and cannot alter rubric scores,
routing, or expert decisions.

Login now sets a signed HttpOnly session cookie. Graph access derives the caller from that
session: students can view their own submissions, supervisors their assigned submissions,
and examiners submissions already routed for review. Coordinator and admin thesis-level graph
access is intentionally denied pending an explicit institutional policy.

## Verification

- Backend Ruff checks passed.
- Focused backend suite: 34 tests passed; full backend suite: 100 tests passed.
- Frontend TypeScript and Vite production build passed.
- Targeted Ruff checks and `git diff --check` passed. Repository-wide Ruff still reports one
  pre-existing unused `FeedbackIssue` import in `services/feedback/student.py`.

## Remaining risks

- Most older API routes still lack authenticated-principal authorization; the session pattern
  added here should be extended across them before production use.
- `SESSION_SECRET` must be replaced and `SESSION_COOKIE_SECURE=true` enabled in shared HTTPS
  environments.
- Historical-version selection, verification history, cross-thesis shared-reference graphs,
  semantic embeddings, and graph exports remain future work.
