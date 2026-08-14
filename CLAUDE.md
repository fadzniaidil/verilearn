# CLAUDE.md

Guidance for Claude Code when working in this repository.

`AGENTS.md` and `docs/project-plan.md` remain the source of truth for product
scope and domain rules. This file summarizes them and adds the local workflow
commands. If the two ever disagree, follow `AGENTS.md`.

## Project Mission

HITL-SVF is a Human-in-the-Loop Student Verification Framework for detecting AI
hallucinations and student inattention in FYP thesis drafts or AI-assisted
academic writing.

It combines automated reference and claim analysis with supervisor review.
Never design the product as a fully autonomous academic judgement system.
Medium-risk, high-risk, low-confidence, or conflicting cases must be routed to
human review.

## Repository Shape

- `docs/`: project documentation and planning.
- `backend/`: FastAPI backend (Python 3.12, raw SQL, PostgreSQL).
- `frontend/`: React + Vite + Tailwind CSS (Node.js 26 target).
- `.logs/`: dated, insert-only change logs.

## Commands

Backend (from `backend/`):

```bash
uv sync
uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
uv run pytest
```

Frontend (from `frontend/`):

```bash
npm install
npm run dev
npm run build
npm run lint
```

Default local database: `postgresql://root@localhost:5432/hitl_svf` (override
with `DATABASE_URL`). Health check: `GET /api/health`.

Docling-based PDF/DOCX Markdown conversion is optional
(`uv sync --extra document-conversion`) and is not required for API startup. On
Intel macOS, skip it unless compatible Docling/Torch wheels are available.

## Technology Constraints

- Frontend: React.js, Vite, Tailwind CSS; runtime target Node.js 26.
- Backend: FastAPI, Python 3.12.
- Persistence: raw SQL with parameterized queries. Do not introduce SQLAlchemy
  or another ORM unless the user explicitly changes this decision.
- Keep configuration targeting Node.js 26 even when a different local Node
  version is used to run tooling.

## Product Layers

1. Input Layer: thesis upload, metadata, version tracking.
2. AI Detection and Analysis Layer: citation extraction, claim analysis,
   hallucination detection, reference verification.
3. Rubric Scoring Engine: existence, credibility, relevance, accuracy.
4. Decision Routing: auto-approval only for low-risk, high-confidence results.
5. HITL Layer: supervisor validation, approve/reject/revision, comments,
   overrides.
6. Data Management and Storage Layer: thesis repository, reference database,
   evaluation records, decision logs, audit trail.
7. Feedback and Learning Layer: student feedback, supervisor analytics, model
   improvement, inattention pattern detection.

## MVP Priority

1. Student thesis upload and versioned submission records.
2. Citation and bibliography extraction.
3. Crossref / DOI reference verification.
4. Basic rubric scoring and risk classification.
5. Supervisor review queue and expert decision workflow.
6. Student feedback for flagged references.

Defer advanced analytics, multi-source academic verification, full
claim-evidence analysis, model retraining, and advanced inattention pattern
detection until the MVP is stable.

## Core Domain Rules

- Store uploaded thesis drafts as versioned records.
- Keep analysis outputs traceable to a submission version.
- Cache external reference verification results for API economy and
  auditability.
- Treat uncertain, missing, low-confidence, or conflicting verification results
  as review-worthy.
- Store expert decisions with comments, timestamps, decision type, and audit
  events.
- Never delete or overwrite prior analysis records on resubmission; create a new
  version or evaluation record.
- Student feedback should explain issues and revision suggestions without
  implying the AI has final academic authority.

## Shared Vocabulary

User, Student, Supervisor, Submission, ThesisVersion, ParsedDocument, Citation,
Reference, ReferenceVerification, Claim, ClaimEvidenceResult, RubricScore,
RiskAssessment, ReviewQueueItem, ExpertDecision, StudentFeedback, AuditEvent.

## Rubric and Routing

Score range 0-20: Existence 0-5, Credibility 0-5, Relevance 0-5, Accuracy 0-5.

Risk bands:

- 0-8: high risk, route to HITL review queue.
- 9-14: medium risk, route to HITL review queue.
- 15-20: low risk, auto-approve only if confidence is high.

Routing rules:

- Low risk + high confidence: auto-approve and log the decision.
- Low risk + low confidence: route to supervisor review.
- Medium risk: route to supervisor review.
- High risk: route to supervisor review and prioritize.
- Any conflict between verification, model, or rubric signals: route to
  supervisor review.

## API Direction

- `POST /api/submissions`
- `POST /api/submissions/{id}/versions`
- `GET /api/submissions/{id}`
- `POST /api/submissions/{id}/analyze`
- `GET /api/submissions/{id}/analysis`
- `POST /api/submissions/{id}/verify-references`
- `GET /api/review-queue`
- `GET /api/review-queue/{id}`
- `POST /api/review-queue/{id}/decision`
- `GET /api/students/{id}/feedback`
- `GET /api/supervisors/{id}/dashboard`

## Engineering Guidance

- Prefer boring, auditable implementation over clever automation.
- Keep backend logic modular around the project layers; keep parsing, reference
  verification, scoring, and routing as separate services/modules.
- Make external academic database connectors configurable; start with
  Crossref / DOI before adding other sources.
- Add tests around scoring, routing, parsing edge cases, and expert decision
  persistence.
- Preserve academic fairness: avoid irreversible AI-only decisions for flagged
  cases.
- Protect student data: avoid sending full thesis content to third-party
  services unless explicitly designed and documented.

## Frontend Guidance

- Build workflow screens first, not marketing pages.
- Student screens: upload status, flagged issues, explanations, revision
  actions.
- Supervisor screens: dense, scan-friendly, review-oriented.
- Review interfaces should show the flagged citation/claim, source metadata,
  model explanation, rubric score, confidence, and decision controls together.
- Analytics stay secondary to review workflow during MVP.

## Documentation Expectations

- Update `docs/project-plan.md` when scope, route names, data models, or major
  sequencing change.
- Keep `MEMORY.md` updated with stable decisions future sessions should know.
- For any project change, add a dated log file in `.logs/` named
  `<YYYY-MM-DD>_<changes>.md`. Logs are insert-only — add a new file rather than
  editing old entries.
- Each log entry should summarize changed files, what changed, verification
  performed, and remaining risks or notes.
- When you change `AGENTS.md`, update this file to match.
