# CLAUDE.md

Guidance for Claude Code when working in this repository.

Read `ARCHITECTURE.md` first. It describes the system **as built** — which layer
lives in which file, which routes and tables exist, which modules are deferred,
and the known gaps. Start there before changing code.

`AGENTS.md` and `docs/project-plan.md` remain the source of truth for product
scope and domain rules. This file summarizes them and adds the local workflow
commands. If the two ever disagree, follow `AGENTS.md`.

Document roles:

| File | Answers |
| --- | --- |
| `ARCHITECTURE.md` | What exists today, and where. |
| `docs/project-plan.md` | What we intend to build, and why. |
| `docs/development-plan.md` | Milestones, service boundaries, quality bars. |
| `docs/database-plan.md` | Schema model, constraints, migration rules. |
| `AGENTS.md` | Rules that govern all work. |

## Project Mission

VERILEARN (AI Learning Cycle) is a human-in-the-loop student verification
framework for detecting AI hallucinations and student inattention in FYP thesis drafts or AI-assisted
academic writing.

It combines automated reference and claim analysis with supervisor review.
Never design the product as a fully autonomous academic judgement system.
Medium-risk, high-risk, low-confidence, or conflicting cases must be routed to
human review.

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

## Repository Shape

- `ARCHITECTURE.md`: the as-built system map.
- `docs/`: project documentation and planning.
- `backend/`: FastAPI backend (Python 3.12, raw SQL, PostgreSQL).
  - `app/api/routes/`, `app/services/`, `app/schemas/`, `app/db/migrations/`
- `frontend/`: React + Vite + Tailwind CSS (Node.js 26 target).
  - `src/pages/`, `src/components/`, `src/api/`, `src/hooks/`, `src/types/`
- `.agents/SOULS/`: role identities for focused work; `.agents/SKILLS/`: stack guides.
- `.agents/MEMORY/logs/`: dated, insert-only change logs.

The repository is past scaffolding. All seven layers have working code. Claim
evidence analysis (2.2) is deterministic extraction plus an optional structured
LLM assessment, not semantic entailment — that depth is still deferred. Match
existing patterns rather than introducing new ones.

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

Default local database: `postgresql://root@localhost:5432/verilearn` (override
with `DATABASE_URL`). Health check: `GET /api/health`.

The Second Brain is an **external Obsidian vault**, not database rows. It is read
in place from `SECOND_BRAIN_VAULT_DIR` (the repo at `research_project/second-brain`),
and VERILEARN never writes vault files itself — conversion, ingestion, synthesis,
and auditing belong to that vault's own `vault_manager.py` CLI. VERILEARN may
(1) stage approved PDFs plus a manifest in `SECOND_BRAIN_STAGING_DIR` and (2) run
the vault's own CLI as a subprocess from an allow-list
(`services/second_brain/vault_cli.py`: import-staged, audit, validate, sync),
recording each run in `vault_tool_runs`. It keeps a provenance ledger
(`second_brain_staging`) of what entered and who approved it, but no copy of the
vault's catalogue or content. Do not add code that writes into the vault
directly. The `research_library_*` tables were dropped in migration 030.

AI verification runs only through local CLI providers, chosen in admin
settings: the Claude Code CLI (`claude_cli`, the default) or the Codex CLI
(`codex_cli`, migration 036). Each runs as a subprocess on its own signed-in
session, so the application stores no API key — and AI steps only work when the
backend runs on a host where the selected CLI is installed and signed in. This is why the project has no container runtime — a
containerised backend cannot reach a signed-in CLI. Do not add HTTP AI providers
or Docker back without the user explicitly asking. Gate AI steps on
`RuntimeAIConfig.is_ready`.

Docling-based PDF/DOCX Markdown conversion is optional
(`uv sync --extra document-conversion`) and is not required for API startup. It
also provides pypdfium2, which the Second Brain AI metadata check needs to read a
staged PDF; without it that check reports `unavailable`. On Intel macOS the extra
pins torch 2.2.2 and numpy<2 (the last torch with Intel-macOS wheels), the same
pair the vault's own venv runs.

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

Table names differ from these domain terms in two places — the database has
`document_references` (not `references`) and `crossref_lookup_cache` (not
`reference_lookup_cache`). Use the real table names in SQL. `claims` and
`claim_evidence_results` do not exist yet.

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

## Implemented API

All routes are mounted under `/api`. Interactive docs: `/api/docs`.

| Area | Routes |
| --- | --- |
| Health | `GET /api/health` |
| Auth | `POST /api/auth/login` |
| Admin | `GET|POST /api/admin/student-supervisor-assignments`, `PATCH /api/admin/student-supervisor-assignments/{id}` |
| Submissions | `POST /api/submissions`, `GET /api/submissions/{id}`, `POST /api/submissions/{id}/versions`, `GET|POST /api/submissions/{id}/versions/{version_id}/markdown` |
| Analysis | `POST /api/submissions/{id}/verify` (stage 02 end to end), `POST /api/submissions/{id}/analyze`, `GET /api/submissions/{id}/analysis`, `POST /api/submissions/{id}/verify-references`, `POST /api/submissions/{id}/analyze-claims`, `GET /api/submissions/{id}/claims`, `POST /api/submissions/{id}/score`, `POST /api/submissions/{id}/references/{reference_id}/second-brain` (stage an approved open-access PDF for the vault) |
| Crawler | `POST /api/v1/crawl/search`, `GET /api/v1/crawl/doi`, `POST /api/v1/crawl/download` |
| Second Brain | `GET /api/second-brain/papers` (provenance ledger), `POST /api/second-brain/uploads` (stage a PDF), `GET|POST /api/second-brain/runs`, `GET /api/second-brain/runs/{id}` (vault CLI runs), `GET|POST /api/second-brain/crawl-jobs`, `GET /api/second-brain/crawl-jobs/{id}` (AI paper search shortlist), `POST /api/second-brain/crawl-jobs/{id}/decisions`, `POST /api/second-brain/crawl-jobs/{id}/stage` (download approved open-access papers to staging), `POST /api/second-brain/staging/{id}/ai-check`, `GET /api/research-library/vault` (attachment status), `GET /api/research-library/markdown-papers`, `GET /api/research-library/markdown-papers/{id}/pdf` (original PDF) |
| Review | `GET /api/review-queue`, `GET /api/review-queue/{id}`, `POST /api/review-queue/{id}/decision`, `GET|POST /api/review-queue/{id}/comments` |
| Students | `GET /api/students/{id}/feedback`, `GET /api/students/{id}/submissions`, `GET /api/students/{id}/supervisors` |
| Supervisors | `GET /api/supervisors/{id}/dashboard`, `GET /api/supervisors/{id}/submissions` |

Do not change existing request/response shapes without saying so explicitly —
the frontend consumes them through `frontend/src/api/`.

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
- For any project change, add a dated log file in `.agents/MEMORY/logs/` named
  `<YYYY-MM-DD>_<changes>.md`. Logs are insert-only — add a new file rather than
  editing old entries.
- Each log entry should summarize changed files, what changed, verification
  performed, and remaining risks or notes.
- When you change `AGENTS.md`, update this file to match.
- When you add a route, table, service module, or page — or when a deferred
  module becomes real — update `ARCHITECTURE.md` in the same change. A stale
  architecture map is worse than none.
