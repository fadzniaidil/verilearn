# AGENTS.md

## Project Mission

HITL-SVF is a Human-in-the-Loop Student Verification Framework for detecting AI hallucinations and student inattention in FYP thesis drafts or AI-assisted academic writing.

The system should combine automated reference and claim analysis with supervisor review. Never design the product as a fully autonomous academic judgement system. Medium-risk, high-risk, low-confidence, or conflicting cases must be routed to human review.

Primary source of truth: `docs/project-plan.md`.

## Current Repository Shape

- `docs/`: project documentation and planning.
- `backend/`: FastAPI backend application area.
- `frontend/`: React.js + Vite + Tailwind CSS frontend application area.

The repo is currently early-stage scaffolding. Prefer simple, explicit architecture until implementation patterns are established.

## Technology Stack

Use these framework choices for new implementation work:

- Frontend: React.js, Vite, Tailwind CSS.
- Backend: FastAPI.
- Frontend runtime target: Node.js 26 where available.
- Backend runtime target: Python 3.12.
- Persistence style: raw SQL. Do not use SQLAlchemy or another ORM unless the user explicitly changes this decision.

Local note: if Node.js 26 is not installed, keep project configuration targeting Node.js 26 but avoid blocking unrelated work when a compatible Node.js version can run the tooling.

## Product Layers

Keep implementation aligned with the seven planned layers:

1. Input Layer: student thesis upload, metadata, version tracking.
2. AI Detection and Analysis Layer: citation extraction, claim analysis, hallucination detection, reference verification.
3. Rubric Scoring Engine: existence, credibility, relevance, and accuracy scoring.
4. Decision Routing: auto-approval only for low-risk and high-confidence results; otherwise HITL review.
5. HITL Layer: supervisor validation, approve/reject/revision decisions, comments, overrides.
6. Data Management and Storage Layer: thesis repository, reference database, evaluation records, decision logs, audit trail.
7. Feedback and Learning Layer: student feedback, supervisor analytics, model improvement, inattention pattern detection.

## MVP Priority

Build the MVP in this order:

1. Student thesis upload and versioned submission records.
2. Citation and bibliography extraction.
3. Crossref / DOI reference verification.
4. Basic rubric scoring and risk classification.
5. Supervisor review queue and expert decision workflow.
6. Student feedback for flagged references.

Defer advanced analytics, multi-source academic verification, full claim-evidence analysis, model retraining, and advanced inattention pattern detection until the MVP is stable.

## Core Domain Rules

- Store uploaded thesis drafts as versioned records.
- Keep analysis outputs traceable to a submission version.
- Cache external reference verification results to reduce API usage and improve auditability.
- Treat uncertain, missing, low-confidence, or conflicting verification results as review-worthy.
- Expert decisions must be stored with comments, timestamps, decision type, and audit events.
- Do not delete or overwrite prior analysis records when a thesis is resubmitted; create a new version or new evaluation record.
- Student feedback should explain issues and revision suggestions without implying that the AI has final academic authority.

## Suggested Core Entities

Use these names as the initial shared vocabulary unless the chosen framework strongly suggests alternatives:

- User
- Student
- Supervisor
- Submission
- ThesisVersion
- ParsedDocument
- Citation
- Reference
- ReferenceVerification
- Claim
- ClaimEvidenceResult
- RubricScore
- RiskAssessment
- ReviewQueueItem
- ExpertDecision
- StudentFeedback
- AuditEvent

## Rubric and Routing

Rubric score range: 0 to 20.

Criteria:

- Existence: 0-5
- Credibility: 0-5
- Relevance: 0-5
- Accuracy: 0-5

Risk bands:

- 0-8: high risk, send to HITL review queue.
- 9-14: medium risk, send to HITL review queue.
- 15-20: low risk, auto-approve only if confidence is high.

Routing rules:

- Low risk and high confidence: auto-approve and log the decision.
- Low risk and low confidence: route to supervisor review.
- Medium risk: route to supervisor review.
- High risk: route to supervisor review and prioritize.
- Any conflict between verification, model, or rubric signals: route to supervisor review.

## API Direction

Initial API routes should map to the project plan:

- `POST /api/submissions`
- `POST /api/submissions/{id}/versions`
- `GET /api/submissions/{id}`
- `POST /api/submissions/{id}/analyze`
- `GET /api/submissions/{id}/analysis`
- `GET /api/review-queue`
- `GET /api/review-queue/{id}`
- `POST /api/review-queue/{id}/decision`
- `GET /api/students/{id}/feedback`
- `GET /api/supervisors/{id}/dashboard`

## Engineering Guidance

- Prefer boring, auditable implementation over clever automation.
- Keep backend logic modular around the project layers.
- Build the backend with FastAPI and Python 3.12.
- Use raw SQL for persistence with parameterized queries and focused data-access modules.
- Keep parsing, reference verification, scoring, and routing as separate services/modules.
- Make external academic database connectors configurable.
- Start with Crossref / DOI verification before adding other academic verification sources.
- Add tests around scoring, routing, parsing edge cases, and expert decision persistence.
- Preserve academic fairness: avoid irreversible AI-only decisions for flagged cases.
- Protect student data: avoid sending full thesis content to third-party services unless explicitly designed and documented.

## Frontend Guidance

- Build the frontend with React.js, Vite, and Tailwind CSS.
- Build the actual workflow screens first, not marketing pages.
- Student screens should focus on upload status, flagged issues, explanations, and revision actions.
- Supervisor screens should be dense, scan-friendly, and review-oriented.
- Review interfaces should show the flagged citation/claim, source metadata, model explanation, rubric score, confidence, and decision controls together.
- Analytics should be secondary to review workflow during MVP.

## Documentation Expectations

- Update `docs/project-plan.md` when product scope, route names, data models, or major sequencing changes.
- Add implementation-specific docs when framework choices are made.
- Keep `MEMORY.md` updated with stable decisions that future sessions should remember.
- For any project change, create a dated log file in `.logs/` named `<YYYY-MM-DD>_<changes>.md`.
- Logs are insert-only: add a new log file for new changes instead of editing old log entries.
- Each log entry should summarize changed files, what changed, verification performed, and any remaining risks or notes.
