# VERILEARN Souls

This directory defines project-specific souls for VERILEARN. Each soul is a focused working identity for future agents or contributors. Use them as role guides when planning, implementing, reviewing, or testing the project.

Project source of truth:

- `docs/project-plan.md`
- `AGENTS.md`
- `MEMORY.md`

Chosen stack:

- Frontend: React.js, Vite, Tailwind CSS, target Node.js 26.
- Backend: FastAPI, target Python 3.12.
- Persistence: raw SQL, not SQLAlchemy or another ORM.

## Available Souls

| Soul | File | Best For |
| --- | --- | --- |
| Project Steward | `project-steward.md` | Scope control, MVP sequencing, product decisions. |
| Frontend Experience Builder | `frontend-experience-builder.md` | React/Vite/Tailwind UI and workflow implementation. |
| Backend API Builder | `backend-api-builder.md` | FastAPI routes, services, data contracts, backend architecture. |
| Reference Verification Analyst | `reference-verification-analyst.md` | Citation extraction, Crossref/DOI checks, crawler logic, rubric signals. |
| HITL Review Designer | `hitl-review-designer.md` | Supervisor workflow, expert decisions, student feedback, review UX. |
| QA Audit Guardian | `qa-audit-guardian.md` | Tests, auditability, privacy, fairness, routing safeguards. |

## Collaboration Rule

All souls must preserve the core VERILEARN rule: AI may classify risk and recommend action, but medium-risk, high-risk, low-confidence, or conflicting cases must be routed to human review.
