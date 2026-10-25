# Frontend workspace redesign — 2026-10-25

## Changed files

- `frontend/src/pages/StudentPage.tsx`, `frontend/src/pages/student.css`, and `frontend/src/components/student/{CurrentSubmissionCard,SubmissionStatusSummary,StudentFeedbackPanel}.tsx`: clarified the student submission, next action, verification summary, feedback, and responsive presentation.
- `frontend/src/pages/SupervisorPage.tsx`: placed the open review case directly after the queue, moved the assigned roster below it, and put secondary analytics in a disclosure section.
- `frontend/src/workspace.css`: strengthened the navigation and work-surface distinction and styled the analytics disclosure.
- `ARCHITECTURE.md`: recorded the frontend arrangement.

## Verification

- `cd frontend && npm run build && npm run lint` passed.
- Inspected the student and sign-in screens in the local browser at desktop width.

## Notes

- Existing API request and response shapes, risk routing, and version history were unchanged.
- Build reports existing large JavaScript chunks from Markdown, diagram, and graph dependencies; this change does not add a new runtime package.
