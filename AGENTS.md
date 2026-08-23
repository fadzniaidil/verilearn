# AGENTS.md

## Project Mission

VERILEARN (AI Learning Cycle) is a human-in-the-loop student verification framework for detecting AI hallucinations and student inattention in FYP thesis drafts or AI-assisted academic writing.

Full framework title: **VERILEARN (AI Learning Cycle): AI Hallucination vs Student Inattention Detection Framework with AI Reference Crawler and Human-in-the-Loop Verification**. Layered architecture diagram: `docs/verilearn-architecture-layers.jpeg`. AI Learning Cycle diagram: `docs/verilearn-ai-learning-cycle.jpeg`.

The system should combine automated reference and claim analysis with supervisor review. Never design the product as a fully autonomous academic judgement system. Medium-risk, high-risk, low-confidence, or conflicting cases must be routed to human review.

Keep the two failure modes distinct: AI hallucination (fabricated sources, invented metadata, unsupported claims) and student inattention (careless citation behavior, repeated metadata mistakes, issues left unrevised across versions). They need different feedback and different routing emphasis.

Primary source of truth for intent: `docs/project-plan.md`.
Primary source of truth for what currently exists: `ARCHITECTURE.md`.

## The VERILEARN AI Learning Cycle

The product narrative is a six-stage loop (`docs/verilearn-ai-learning-cycle.jpeg`):

1. **Student Submission** - upload draft, attach references, complete the AI-use checklist.
2. **AI Verification** - check citation patterns, detect evidence risks, generate feedback prompts.
3. **Reference Crawler and Verification** - verify source existence, check DOI/database records, assess reliability.
4. **Risk Routing** - high risk to supervisor review, medium risk to guided verification, low risk to student revision.
5. **Human (Supervisor) Review** - review flagged cases, validate evidence quality, guide revision decisions.
6. **Student Reflection and Revision** - review feedback, revise claims and sources, resubmit.

Stage 6 re-enters stage 1: a revision is a new version, never an overwrite. The
stages map onto the seven implementation layers below - stages are what the user
does, layers are where the code lives.

## Current Repository Shape

- `ARCHITECTURE.md`: as-built system map — layers, routes, tables, deferred modules, known gaps.
- `docs/`: project documentation and planning.
- `backend/`: FastAPI backend (`app/api/routes/`, `app/services/`, `app/schemas/`, `app/db/migrations/`).
- `frontend/`: React.js + Vite + Tailwind CSS (`src/pages/`, `src/components/`, `src/api/`, `src/hooks/`, `src/types/`).
- `.agents/SOULS/`: focused working identities. `.agents/SKILLS/`: stack-specific guides.
- `.agents/MEMORY/logs/`: dated, insert-only change logs.

The repo is past scaffolding. All seven layers have working code except claim-evidence analysis (2.2), which is deliberately deferred. Prefer simple, explicit architecture, and follow the patterns already established rather than introducing new ones. Read `ARCHITECTURE.md` before changing code.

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
2. AI Detection and Analysis Layer: citation extraction, claim analysis, hallucination detection, and the AI Reference Crawler Module for automated reference verification.
3. Rubric Scoring Engine (AI pre-scoring): existence, credibility, relevance, and accuracy scoring. It prioritizes and explains review work; it is never the final academic mark.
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

Use these names as the shared domain vocabulary. Note that two live table names differ: the database has `document_references` (not `references`) and `crossref_lookup_cache` (not `reference_lookup_cache`). Use the real table names in SQL. `claims` and `claim_evidence_results` do not exist yet.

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

All routes are mounted under `/api`; interactive docs at `/api/docs`. See `ARCHITECTURE.md` for the full implemented inventory. The core workflow routes:

- `POST /api/auth/login`
- `POST /api/admin/student-supervisor-assignments`
- `POST /api/submissions`
- `POST /api/submissions/{id}/versions`
- `GET /api/submissions/{id}`
- `POST /api/submissions/{id}/analyze`
- `GET /api/submissions/{id}/analysis`
- `POST /api/submissions/{id}/verify-references`
- `POST /api/submissions/{id}/score`
- `POST /api/v1/crawl/search`, `GET /api/v1/crawl/doi`, `POST /api/v1/crawl/download`
- `GET /api/review-queue`
- `GET /api/review-queue/{id}`
- `POST /api/review-queue/{id}/decision`
- `GET /api/students/{id}/feedback`
- `GET /api/supervisors/{id}/dashboard`

Do not change existing request/response shapes without saying so explicitly; the frontend consumes them through `frontend/src/api/`.

## Engineering Guidance

- Prefer boring, auditable implementation over clever automation.
- Keep backend logic modular around the project layers.
- Build the backend with FastAPI and Python 3.12.
- Use raw SQL for persistence with parameterized queries and focused data-access modules.
- Keep parsing, reference verification, scoring, and routing as separate services/modules.
- Make external academic database connectors configurable. A missing API key must disable that one source, never fail the whole verification run.
- Start with Crossref / DOI verification before adding other academic verification sources.
- Record the originating source on every crawled record so cross-source conflicts stay visible.
- Never integrate Sci-Hub or any access-bypass source. Paywalled or unresolvable sources are marked unavailable and review-worthy. Google Scholar goes through the licensed search API only, never direct scraping.
- Migrations are immutable once applied: add a new numbered SQL file, never edit an existing one. Keep migrations additive and non-destructive.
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

- Update `ARCHITECTURE.md` in the same change whenever you add a route, table, service module, or page, or when a deferred module becomes real. A stale architecture map is worse than none.
- Update `docs/project-plan.md` when product scope, route names, data models, or major sequencing changes.
- Keep `CLAUDE.md` in step with this file.
- Add implementation-specific docs when framework choices are made.
- Keep `MEMORY.md` updated with stable decisions that future sessions should remember.
- For any project change, create a dated log file in `.agents/MEMORY/logs/` named `<YYYY-MM-DD>_<changes>.md`.
- Logs are insert-only: add a new log file for new changes instead of editing old log entries.
- Each log entry should summarize changed files, what changed, verification performed, and any remaining risks or notes.
