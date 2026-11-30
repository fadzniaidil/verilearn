# MEMORY.md

## Stable Project Context

The NALI thesis development pilot (2026-10-25) uses separate, labelled local student
records and a pilot supervisor. Real thesis files and pilot credentials are Git ignored
under `NALI-thesis/`. Searchable PDFs use their embedded text for fast conversion, with
missing-page and text-only warnings routed to human review; PDFs below 85% readable
pages use Docling. Wrapped bibliography lines must stay together before Crossref lookup.
An unscorable draft is marked `review_required` without fabricating a rubric score.
Docling OCR runs in a CPU subprocess with configurable defaults of 100 pages and 600 seconds;
larger or timed-out PDFs keep their original version and require supervisor review.
For PDFs that prepend a scanned originality report, a guarded text-layer suffix path
can extract the thesis while recording omitted leading pages and unreadable pages.

Routing thresholds remain policy defaults until evaluated against a representative,
independently adjudicated sample that includes cases the system auto-approved.
`backend/app/services/scoring/evaluation.py` provides an offline comparison; synthetic
examples and supervisor verdicts from routed cases alone cannot establish an
auto-approval error rate. Keep unjudged cases separate from approvals.

The Second Brain is the Obsidian vault at `research_project/second-brain`, read in place
from `SECOND_BRAIN_VAULT_DIR`. VERILEARN reads; that vault's own CLI writes. The
`research_library_*` tables were dropped in migration 030 — do not reintroduce a database
catalogue or ingestion endpoints. Paper notes give metadata and DOI; each note's `source_md`
gives the full text excerpts come from.

Two things to remember about the vault's evidence quality: every note is currently
`review_status: ai-generated` with `evidence_strength: low`, and grounding an AI
hallucination check on AI-written notes is weaker than it looks — which is why
`review_status` travels with every excerpt through to the supervisor. And the vault is
optional: when unattached, grounded checks report themselves unverified rather than clean.

AI verification uses local CLI providers only, run as subprocesses through
`services/ai_cli.py`: the Claude Code CLI (`claude_cli`, default) and, since migration 036,
the Codex CLI (`codex_cli`). Both are kept deliberately (user decision, 2026-10-08). The HTTP providers (OpenAI, Anthropic, Ollama) were
removed in migration 029, along with `encrypted_api_key` and `AI_SETTINGS_ENCRYPTION_KEY`.
The application stores no AI credential of any kind.

The consequence to remember: the `claude` binary must be installed and signed in **for the
process running the backend**. This is why the project has no container runtime: a
containerised backend cannot reach a signed-in CLI. When it is unavailable the behaviour
is deliberate and visible — the run adds an explicit note and marks the stage failed, so an
unchecked reference is never mistaken for a clean one.

Gate AI work on `RuntimeAIConfig.is_ready`, never on a key. Only bounded
claim/citation/reference metadata and ingested-paper excerpts are transmitted; disagreements
and low-confidence outputs route to supervisor review. Provider, model, and prompt version
are stored in the claim evidence JSON. Admin settings live at `/api/admin/ai-settings`
(model and enablement only).

Model: this deployment runs **`claude-sonnet-5`**. It was switched to `claude-opus-5` on
2026-09-22 and back to Sonnet on 2026-09-23 at the user's request; both were verified with
Test connection. The value lives in `ai_provider_settings`, so it is database state, not
code - the fallbacks in `core/config.py`, migration 029, and `.env.example` also say
`claude-sonnet-5` and apply only when no settings row exists. The model string is passed
straight to `claude --model` with no allowlist, so a typo saves cleanly and only fails when
verification runs; use Test connection after changing it.

Observed difference while Opus was set, on the same four references: Sonnet returned
confidence 0.35-0.40 with generic wording; Opus returned 0.50 and checked volume-against-year
consistency for the journal. Both correctly declined to assert fabrication. Worth knowing if
the check's reasoning quality ever becomes the constraint.

AI hallucination analysis is ingestion-first: retrieve bounded excerpts from non-rejected,
successfully extracted research-library papers; call AI only for grounded claims; require the
model to cite supplied evidence IDs; and treat missing evidence as unverified/human-review,
not as proof of hallucination.

The project was renamed from HITL-SVF to **VERILEARN (AI Learning Cycle)** on 2026-08-24.
The rename went all the way down: Postgres database `hitl_svf` -> `verilearn`, docker compose
project `hitl-svf` -> `verilearn`, session cookie `hitl_svf_session` -> `verilearn_session`,
logger prefix `hitl_svf.` -> `verilearn.`, backend package `hitl-svf-backend` ->
`verilearn-backend`, demo accounts `@hitlsvf.edu.my` -> `@verilearn.edu.my` (migration
`026_verilearn_demo_email_domains.sql`). Old `@hitl-svf.test` sign-in aliases still resolve.
Pre-rename database data lives in the old `hitl_svf` database, which is left untouched.

The repository is for VERILEARN: an AI hallucination vs student inattention detection framework with an AI-assisted reference verification and human-in-the-loop review. The product narrative is the six-stage AI Learning Cycle (`docs/verilearn-ai-learning-cycle.jpeg`); the seven implementation layers (`docs/verilearn-architecture-layers.jpeg`) remain the technical model.

The project plan lives at `docs/project-plan.md` and is currently the main source of truth.

The repository has a working backend and frontend. Read `ARCHITECTURE.md` for the
current routes, tables, and known gaps before changing the implementation.

## Chosen Technology Stack

Frontend:

- React.js
- Vite
- Tailwind CSS
- Bootstrap / Material Dashboard assets are used for role dashboards and workflow UI.
- Target runtime: Node.js 26 where available

Backend:

- FastAPI
- Target runtime: Python 3.12
- Persistence style: raw SQL, not SQLAlchemy or another ORM
- Default local database: PostgreSQL at `postgresql://root@localhost:5432/verilearn`
- Docling document conversion is an optional backend extra named `document-conversion`; keep default installs able to run without it on Intel macOS.

Local environment observed on 2026-06-02:

- Node.js: `v22.22.2`
- Python: `3.12.2`

## Product Intent

VERILEARN helps review FYP thesis drafts or AI-assisted academic writing. It detects fake citations, weak or unsupported claims, semantic inconsistency, and careless citation behavior. It should help supervisors make better decisions, not replace them.

The academic integrity principle is important: the AI can classify risk and recommend action, but medium-risk, high-risk, conflicting, or low-confidence cases must go to a human expert.

## Planned Architecture

The system has seven layers:

1. Input Layer
2. AI Detection and Analysis Layer
3. Rubric Scoring Engine
4. Decision Routing
5. Human-in-the-Loop Review Layer
6. Data Management and Storage Layer
7. Feedback and Learning Layer

## MVP Focus

The first MVP should focus on reference hallucination detection and supervisor review.

Build first:

1. Student thesis upload.
2. Versioned submission storage.
3. Citation and bibliography extraction.
4. Crossref / DOI verification.
5. Basic rubric scoring.
6. Risk classification.
7. Supervisor review queue.
8. Expert decision workflow.
9. Student feedback for flagged references.

Defer:

- Multi-source verification beyond Crossref.
- Standalone reference-discovery routes, runtime source settings, and PDF download indexing were removed on 2026-06-08.
- Advanced semantic/model-based claim-evidence analysis (the deterministic MVP is implemented).
- Advanced inattention pattern detection.
- Model retraining loop.
- Deep analytics dashboard.

## Routing Memory

Rubric score is 0 to 20:

- Existence: 0-5
- Credibility: 0-5
- Relevance: 0-5
- Accuracy: 0-5

Risk bands:

- 0-8: high risk.
- 9-14: medium risk.
- 15-20: low risk.

Routing:

- Low risk and high confidence can be auto-approved.
- Low risk with low confidence goes to human review.
- Medium risk goes to human review.
- High risk goes to human review and should be prioritized.
- Conflicting verification, model, or rubric results go to human review.

## Data Vocabulary

Use this shared domain vocabulary unless implementation choices require better names:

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

## Initial API Vocabulary

Planned endpoints:

- `POST /api/auth/login`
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

## Implemented MVP Notes

- Role-aware MVP login now exists at `POST /api/auth/login` and authenticates with username/password.
- The MVP role vocabulary is `student`, `supervisor`, `admin`, `examiner`, and `programme_coordinator`.
- `users` now has unique `username` and `password_hash`; passwords are stored with PBKDF2-SHA256 hashes.
- Raw passwords must not be stored in the database. Demo passwords are documented in logs/UI for local workflow testing only.
- Frontend navigation is permission-gated with Bootstrap / Material Dashboard styling from `bootstrap/`.
- Application navigation is database-backed through `navigation_items` and `/api/navigation/items`; stored page keys may only select implemented React pages, never executable code.
- Role pages currently include Student, Supervisor, Admin, Examiner, and Coordinator views.
- The auth implementation is a demo workflow profile layer for development, not production identity management.
- Students must have at least one active supervisor assignment before creating a submission.
- Supervisors may exist with zero students.
- Admins can assign students to supervisors with `POST /api/admin/student-supervisor-assignments`.
- Student-supervisor relationships are stored in `student_supervisor_assignments`.
- Thesis version uploads now create Markdown review artifacts stored on `thesis_versions` as `markdown_path`, `markdown_status`, `markdown_engine`, `markdown_warnings`, and `markdown_error`.
- Thesis uploads accept DOCX, PDF, TXT, and Markdown with a configurable 50 MB default limit; empty/unsupported/oversized files are rejected before a version is recorded, and per-submission locking protects version allocation.
- Students can review uploaded work through the generated Markdown copy; the original upload remains the audit source.
- Existing versions can generate Markdown on demand with `POST /api/submissions/{submission_id}/versions/{version_id}/markdown`.
- Markdown review conversion now uses Docling for supported document formats such as PDF and DOCX; OpenDataLoader and `pypdf` were removed from the Markdown review pipeline on 2026-06-05.
- Docling PDF Markdown conversion is forced to CPU because the local environment hit CUDA `no kernel image is available for execution on the device` errors during PDF conversion.
- A first read-only Evidence Workspace now derives a submission-scoped claim → citation → reference → verification graph from PostgreSQL; PostgreSQL remains authoritative and no external vault is imported.
- The Evidence Workspace is assignment-filtered by supervisor path ID but is not production-secure until backend authentication derives the caller identity from a validated session/token.
- The project-native second brain lives in `backend/app/services/second_brain/` and `frontend/src/components/second-brain/`; it derives thesis/version/claim/citation/reference/verification graphs from PostgreSQL and imports no external vault content.
- `GET /api/submissions/{id}/knowledge-graph` validates a signed HttpOnly session and permits student-own, supervisor-assigned, or examiner-routed access. Coordinators/admins remain excluded from thesis-level graphs pending an explicit policy.
- Admin crawler ingestion uses `research_library_papers`, `research_library_sources`, and `research_library_reference_links` from migration 020. It is authenticated, idempotent, provenance-preserving, and exact-normalized-DOI-only; it does not yet extract full-text claims or concepts.
- Migration 022 and `services/second_brain/content_ingestion.py` copy validated local crawler PDFs into `backend/storage/second-brain/papers/<paper>/v<version>/`, produce `extracted.md` with Docling, and store immutable checksum/parser/status provenance in `research_library_content_versions`.
- `GET /api/research-library/papers` is the safe admin/supervisor catalogue. It exposes bibliographic and ingestion status only, never storage paths, extracted text, admin actor IDs, or other students' thesis details.
- Milestone 3 citation extraction still uses `python-docx` for DOCX parsing, while Markdown review-copy conversion uses Docling.
- Parsed document runs are stored against thesis versions and are not overwritten by later analysis.
- Parser uncertainty is explicit through flags such as `unsupported_document_format`, `bibliography_not_detected`, `no_citations_detected`, and `docx_parse_error`.
- Reference rows use the database table name `document_references` to avoid the PostgreSQL `REFERENCES` keyword while preserving the domain vocabulary `Reference` in schemas/UI.
- Milestone 4 verifies extracted references against Crossref using DOI lookup when a DOI exists and bibliographic lookup otherwise.
- Crossref lookup responses are cached in `crossref_lookup_cache`; each verification still creates a `reference_verifications` record for auditability.
- The Crossref/DOI reference verification service stores `reference_verifications.evidence_json` with lookup details and DOI/title/author/year match features.
- `POST /api/submissions/{id}/verify-references` is the reference verification API.
- Verification states include `verified`, `not_found`, `uncertain`, `conflict`, and `lookup_failed`; anything except high-confidence `verified` remains review-worthy.
- The standalone `crawl-backend` search/DOI/download workflow has been integrated into the main FastAPI app under `/api/v1/crawl`; it stores downloaded/indexed open-access paper metadata in `reference_crawler_papers` and audit events, but it is supporting evidence only, not autonomous academic judgement.
- The crawler targets legal/open-access sources first: Crossref, arXiv, OpenAlex, and Unpaywall, with optional Scopus/IEEE/SerpAPI credentials. Do not add Sci-Hub or access-bypass sources; mark restricted/paywalled results as review-worthy instead.
- `/api/v1/crawl/search` defaults `full_text_only` to true and enriches DOI/abstract links into open-access PDF URLs where possible.
- Milestone 5 stores `rubric_scores`, `risk_assessments`, and `review_queue_items`.
- `POST /api/submissions/{id}/score` scores the latest parsed document and routes the submission.
- Claim analysis is implemented through immutable `claim_analysis_runs`, `claims`, and `claim_evidence_results`; relevance uses it when available and otherwise retains the limited citation/reference coverage proxy.
- Low risk plus high confidence can set a submission to `approved`; medium/high risk or low-confidence/uncertain/conflicting cases set `review_required` and create a queue item.
- Milestone 6 adds supervisor review queue endpoints and `expert_decisions`.
- Expert decisions support `approve`, `reject`, and `revision_required`; comments are required for reject/revision.
- Review queue details include parsed evidence, Crossref verification evidence, rubric score, risk assessment, and prior decisions.
- Expert decisions mark queue items `decided`, update submission status, and create audit events.
- Milestone 7 adds `student_feedback` and `GET /api/students/{id}/feedback`.
- Student feedback is created when an expert decision is recorded and includes decision status, supervisor comments, specific reference issues, evidence, and revision suggestions.
- Feedback wording must remain constructive and must say automated checks support review rather than replace academic judgement.
- Milestone 8 adds `GET /api/supervisors/{id}/dashboard`.
- Supervisor dashboard is a derived read model from stored submissions, risk assessments, review queue items, expert decisions, and student feedback; no analytics table was added.
- Dashboard exposes workload counts, risk trends, decision outcomes, confidence by decision outcome, repeated issue patterns, and an expert feedback dataset without student names.
- Learning policy `priority-v1` uses at least 3 supervisor decisions and a 2/3 reject-or-revision rate to promote only existing human-review cases to high priority; every application is stored in `learning_policy_applications`, and auto-approval eligibility is immutable under learning.

## Important Product Constraints

- Do not make the system fully autonomous for high-risk academic decisions.
- Preserve thesis upload versions and audit history.
- Store expert decisions, comments, overrides, and timestamps.
- Use raw SQL for database persistence and keep queries parameterized, explicit, and auditable.
- Cache Crossref/DOI verification results where possible.
- External academic APIs may have limits, so start with Crossref / DOI.
- Protect student data and avoid unnecessary external sharing of full thesis content.
- Every project change should be logged in `.agents/MEMORY/logs/<YYYY-MM-DD>_<changes>.md` with changed files, summary, verification, and notes.
- Logs are insert-only: create a new log file for new changes instead of editing previous log files.

## Open Decisions

Current frontend visual direction (2026-09-25): `frontend/src/workspace.css` overrides the
legacy styling with the Clear evidence palette and component treatments. See
`docs/frontend-design.md`; retain labelled risk states and human review controls.

- How to replace MVP demo login with production authentication, password/session handling, and backend authorization enforcement.
- Whether low-risk auto-approval should be enabled immediately or only after validation data is collected.
- What confidence threshold should trigger HITL review.
- Which institutional academic database APIs are actually available.
- How expert overrides should influence future scoring or model improvement.
# Repository research-paper corpus

The admin/supervisor Research papers page reads the 132 supplied Markdown papers from `backend/second_brain_seed/paper_md`. Keep this immutable seed outside `backend/storage`. Markdown must remain read-only and rendered as escaped text unless a strictly sanitized renderer is introduced.
