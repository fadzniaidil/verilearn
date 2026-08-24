# VERILEARN Architecture

**VERILEARN (AI Learning Cycle): AI Hallucination vs Student Inattention Detection Framework with AI Reference Crawler and Human-in-the-Loop Verification**

This document describes the system **as built**. `docs/project-plan.md` describes what is
intended; this file describes what exists in the repository today, with the concrete files,
routes, and tables that implement each layer.

Layer diagram: `docs/verilearn-architecture-layers.jpeg`.
AI Learning Cycle diagram: `docs/verilearn-ai-learning-cycle.jpeg`.

When the two disagree, this file is wrong and should be corrected — the code is the truth.

## Cycle-to-Layer Map

The six user-facing stages of the VERILEARN AI Learning Cycle map onto the
implementation layers documented below:

| Cycle stage | Implemented by |
| --- | --- |
| 1. Student Submission | Layer 1 — submission and version routes, upload storage. |
| 2. AI Verification | Layer 2.1–2.3 — parsing, citation extraction, claim analysis (2.2 deferred). |
| 3. Reference Crawler and Verification | Layer 2.4 — Crossref/OpenAlex/arXiv crawler and verification cache. |
| 4. Risk Routing | Layers 3 and 4 — rubric scoring engine and decision routing. |
| 5. Human (Supervisor) Review | Layer 5 — review queue, expert decisions, audit events. |
| 6. Student Reflection and Revision | Layer 7 — student feedback, revision resubmission as a new version. |

Layer 6 (Data Management and Storage) underlies every stage rather than being a
stage of its own.

## Framework Purpose

Ensure academic integrity by detecting AI hallucinations and student inattention in thesis
writing through a hybrid AI-human approach with automated reference verification.

The system separates two failure modes that look similar in the text but need different
responses:

- **AI hallucination** — fabricated sources, invented metadata, unsupported factual claims.
- **Student inattention** — careless citation behavior, repeated metadata mistakes, issues
  left unrevised across versions.

**The governing rule:** AI classifies risk and recommends. It never issues a final academic
judgement. Medium-risk, high-risk, low-confidence, and conflicting cases must reach a human.

## System Shape

```text
frontend/  React 19 + Vite + Tailwind v4 (TypeScript)   →  /api/*  →  backend/  FastAPI
                                                                          │
                                                              raw SQL (psycopg, no ORM)
                                                                          ▼
                                                                     PostgreSQL
                                                                          ▲
                                                  external: Crossref, OpenAlex, arXiv,
                                                  Unpaywall, Scopus*, IEEE*, SerpAPI*
                                                                  (* optional, key-gated)
```

Backend and frontend run independently in development. The backend applies migrations on
startup (`lifespan` → `run_migrations()` in `backend/app/main.py`).

## Layer Map

The seven layers from the diagram, mapped to real code.

### 1. Input Layer

Student uploads a thesis draft; every upload becomes a new version, never an overwrite.
Accepted draft formats are DOCX, PDF, TXT, and Markdown, with a configurable 50 MB default
limit. Empty, oversized, and unsupported uploads return `422` and do not create version
records. A per-submission PostgreSQL advisory lock serializes version-number allocation.

| Concern | Implementation |
| --- | --- |
| Submission + version records | `backend/app/services/submissions.py` |
| Upload / version routes | `POST /api/submissions`, `POST /api/submissions/{id}/versions` |
| Markdown review copy | `backend/app/services/parsing/markdown_converter.py` |
| Tables | `submissions`, `thesis_versions` |

DOCX conversion uses the standard `python-docx` runtime dependency and works in both
backend Docker targets. PDF conversion uses the optional Docling `document-conversion`
extra (`uv sync --extra document-conversion`). Conversion failures are recorded and can
be regenerated later. Docling runs on CPU deliberately, so a mismatched local CUDA stack
cannot break conversion.

### 1.1 Role-Aware Access Layer

An MVP login surface for workflow testing — **not** production identity management. Login
now sets a signed, HttpOnly, SameSite session cookie. The thesis knowledge-graph endpoint
validates that cookie and derives its resource scope from the authenticated user; most older
routes still need the same centralized authorization treatment.

Roles: student, supervisor, admin, examiner, programme coordinator.
Implemented in `backend/app/services/auth.py`, `backend/app/services/admin.py`,
`POST /api/auth/login`, `POST /api/admin/student-supervisor-assignments`.
Tables: `users`, `student_supervisor_assignments`.

Rules that hold today:

- A student needs at least one active supervisor assignment before creating a submission.
- A supervisor may have zero assigned students.
- Only supervisors (or explicitly authorized expert roles) record academic decisions.
- Admin, examiner, and coordinator views must never become autonomous decision paths.

### 2. AI Detection and Analysis Layer

| Module | Status | Implementation |
| --- | --- | --- |
| 2.1 Hallucination Detection Engine | MVP — reference verification plus deterministic and optional LLM claim-evidence signals | `services/references/verification.py`, `services/claims/{analysis,ai_provider}.py` |
| 2.2 Argument and Claim Analysis | MVP — deterministic extraction/alignment with optional structured LLM assessment | `services/claims/{analysis,ai_provider}.py` |
| 2.3 Citation and Text Processing | Implemented | `services/parsing/{documents,docx_parser,markdown_converter}.py` |
| 2.4 AI Reference Crawler Module | Implemented | `services/references/{crawler_sources,crawler_repository,pdf_downloader,crossref}.py` |
| 2.5 AI Preliminary Risk Classification | Implemented | `services/scoring/routing.py` |

Routes: `POST /api/submissions/{id}/analyze`, `GET /api/submissions/{id}/analysis`,
`POST /api/submissions/{id}/verify-references`, `POST /api/submissions/{id}/analyze-claims`,
`GET /api/submissions/{id}/claims`.
Tables: `parsed_documents`, `citations`, `document_references`, `reference_verifications`,
`crossref_lookup_cache`, `claim_analysis_runs`, `claims`, `claim_evidence_results`.

Claim analysis is local and deterministic: it does not send thesis content to an external
model. It extracts factual, quantitative, causal, and comparative statements; aligns them
with same-paragraph citations, bibliography records, and the latest external verification;
records corroborated/uncertain/conflicting factuality signals; flags conservative possible
contradictions; and calculates evidence-based argument strength. Outputs are immutable per
run and supervisor-visible. They are review evidence, not truth labels or final judgement.

An optional OpenAI Responses API enhancement is available through admin configuration or,
for backward-compatible deployment configuration, when both `AI_CLAIM_ANALYSIS_ENABLED=true`
and `OPENAI_API_KEY` are set. Anthropic Claude and authenticated Ollama Cloud are also
supported through the admin setup. It sends only each
extracted claim and aligned citation/reference metadata, never the full thesis, requests
strict structured output, sets `store: false`, and records model/prompt provenance in the
existing evidence JSON. Missing configuration or provider failure preserves deterministic
analysis. Low-confidence output and AI/deterministic disagreement require human review;
disagreement is stored as conflicting/unverified rather than silently overwriting evidence.
Additional settings include `OPENAI_BASE_URL`, `OPENAI_CLAIM_MODEL`,
`OPENAI_REQUEST_TIMEOUT_SECONDS`, `OLLAMA_API_KEY`, `OLLAMA_BASE_URL`,
`OLLAMA_CLAIM_MODEL`, `OLLAMA_REQUEST_TIMEOUT_SECONDS`, and `AI_CLAIM_BATCH_SIZE`.

Administrators configure OpenAI, Anthropic Claude, or Ollama Cloud from the Admin workspace. Admin-only
routes `GET/PUT /api/admin/ai-settings` expose provider, model, enablement, and masked key
status; `POST /api/admin/ai-settings/test` performs a bounded connection test. Keys entered
in the browser are encrypted with PostgreSQL `pgcrypto` using
`AI_SETTINGS_ENCRYPTION_KEY` and are never returned by the API. Migration 023 adds
`ai_provider_settings`; the UI is `frontend/src/components/admin/AISettingsPanel.tsx`.
Configuration changes are audited without recording the key.

Migration 025 extends the provider constraint to include `ollama`. Ollama Cloud uses the
native `/api/tags` and `/api/chat` endpoints at `https://ollama.com` with bearer-key
authentication and JSON-schema-constrained claim assessments.

Migration 024 removes obsolete `NOT NULL` requirements from legacy
`research_library_papers.crawler_paper_id` and `source_db` columns in databases that applied
an early migration 020. Source provenance remains mandatory in `research_library_sources`.

Claim hallucination analysis is ingestion-first. `services/claims/grounding.py` retrieves up
to three bounded excerpts from the latest successfully extracted Markdown versions in the
research library, prioritizing an exact DOI/reference link and then lexical relevance across
non-rejected ingested papers. The configured AI is called only for claims with retrieved
excerpts. Its structured response must cite supplied evidence IDs; an unknown ID invalidates
the assessment and forces review. With no ingested evidence, the claim is `unverified` with
`no_ingested_paper_evidence`—never declared hallucinated from absence alone. Retrieved excerpts
and AI provenance are stored in the immutable claim-evidence record and shown to supervisors.

#### 2.4 Crawler Sources

Metadata crawling, multi-source search, similarity matching, existence validation.

| Source | Status | Gate |
| --- | --- | --- |
| Crossref / DOI | Primary verifier | none |
| OpenAlex, arXiv, Unpaywall | Supporting (OA discovery, DOI enrichment, full-text resolution) | none |
| Scopus | Optional | `SCOPUS_API_KEY` |
| IEEE Xplore | Optional | `IEEE_XPLORE_API_KEY` |
| Google Scholar | Optional, via SerpAPI | `SERPAPI_API_KEY` |
| ACM Digital Library | **Planned** — no open public API | — |

Crawler routes: `POST /api/v1/crawl/search`, `GET /api/v1/crawl/doi`,
`POST /api/v1/crawl/download`. Table: `reference_crawler_papers`.

Non-negotiable crawler rules:

- Every crawled record stores its originating `source_db` so supervisors can weigh source
  authority and cross-source conflicts stay visible.
- A missing API key disables that one source; it never fails the whole verification run.
- Paywalled or unresolvable sources are marked unavailable and review-worthy, never guessed.
- **Sci-Hub or any access-bypass source must not be integrated.** Google Scholar goes
  through the licensed search API only — never direct scraping.
- The crawler supports verification and supervisor evidence gathering. It does not decide.

### 3. Rubric Scoring Engine (AI Pre-Scoring)

`backend/app/services/scoring/routing.py` → `POST /api/submissions/{id}/score`.
Tables: `rubric_scores`, `risk_assessments`.

Score 0–20, four criteria at 0–5 each: existence, credibility, relevance, accuracy.
Migration 016 enforces that `total_score` equals the sum of the four criteria.

It is a **pre-score**: it prioritizes and explains review work and a supervisor can override
it. It is never the final academic mark.

Relevance uses the latest stored claim-evidence analysis when available and falls back to
citation/reference coverage when claim analysis has not run.

### 4. Decision Routing

| Total | Risk | Routing |
| ---: | --- | --- |
| 0–8 | High | HITL review, prioritized |
| 9–14 | Medium | HITL review |
| 15–20 | Low | Auto-approve **only** if confidence is high |

Low risk with low confidence, and any conflict between verification, model, or rubric
signals, routes to review. Threshold: `HIGH_CONFIDENCE_THRESHOLD = 0.82` in `routing.py`.

`NoReferencesToScoreError` distinguishes "parsed but zero references" (→ `409`, check the
parsing output) from a genuinely missing submission (→ `404`).

### 5. Human-in-the-Loop Layer

`backend/app/services/review/queue.py`; routes `GET /api/review-queue`,
`GET /api/review-queue/{id}`, `POST /api/review-queue/{id}/decision`.
Tables: `review_queue_items`, `expert_decisions`.

Decisions: approve, reject, revision required. Comments are **required** for reject and
revision-required. Every decision updates submission and queue status and writes an audit
event. Review detail returns parsed evidence, verification results, rubric score, risk
assessment, and prior decisions together, so the reviewer sees the claim beside its evidence.

The supervisor Evidence Workspace is a read-only, version-scoped view over existing records:
`GET /api/supervisors/{supervisor_id}/submissions/{submission_id}/evidence-workspace`.
`backend/app/services/supervisors/evidence_workspace.py` derives claim → citation → reference →
latest-verification relationships without writing a separate vault or calling an external AI.
The query requires the submission's assigned `supervisor_id` to match the route scope and
returns `404` for unknown or unassigned combinations. This is tenancy filtering, not complete
authorization because this older Evidence Workspace route does not yet validate the signed
session. The knowledge-graph route below does validate it.

The project-native second brain is implemented in
`backend/app/services/second_brain/{graph,access}.py` and exposed through authenticated route
`GET /api/submissions/{submission_id}/knowledge-graph`. It derives a current-version graph
with thesis, version, claim, citation, reference, and latest-verification nodes. Edges preserve
only relationships stored by parsing and claim evidence; the service never guesses missing
links, calls an external model, or changes scoring. Access is student-own, supervisor-assigned,
or examiner-routed. Coordinators and admins remain excluded from thesis text graphs until an
explicit institutional access policy exists.

Admins curate crawler records into the shared second-brain research library through
`GET /api/admin/research-library/candidates`, `GET /api/admin/research-library/papers`, and
`POST /api/admin/research-library/ingest`. These routes validate the signed session and require
the database user role `admin`; the mutation also rejects foreign browser origins. Migration
020 adds `research_library_papers`, `research_library_sources`, and
`research_library_reference_links`. Ingestion snapshots crawler provenance, converges sources
on a normalized DOI, is idempotent per crawler record, records the real admin actor, and links
existing thesis references only through exact DOI matches. It performs no full-text or AI
claim extraction. New library nodes remain `unreviewed` and review-worthy in thesis graphs.

Actual downloaded paper content is ingested through
`POST /api/admin/research-library/papers/{paper_id}/content` or automatically during initial
metadata promotion when a safe local crawler PDF exists. Migration 022 adds immutable
`research_library_content_versions`. The service validates that the source resolves beneath
the configured crawler directory, rejects symlinks/non-PDF/empty/oversized content, checks the
`%PDF-` header, copies it atomically while recording SHA-256 and size, and uses the existing
Docling Markdown converter. Runtime artifacts live under
`backend/storage/second-brain/papers/{paper_id}/v{version}/source.pdf|extracted.md` locally, or
`/app/storage/second-brain` in Docker. Conversion failures preserve the copied source and an
immutable failed attempt for human review. Successful Markdown is available from authenticated
`GET /api/admin/research-library/papers/{paper_id}/content/{artifact_id}/markdown`.

Authenticated admins and supervisors list safe shared-library metadata through
`GET /api/research-library/papers`. The catalogue includes bibliographic metadata, OA/license,
review and content status, source count, and linked-reference count. It omits filesystem paths,
extracted text, audit actors, and cross-student thesis details. Other roles receive `403`.

### 6. Data Management and Storage Layer

PostgreSQL, raw SQL via `psycopg`, parameterized queries only. **No ORM.** Migrations are
explicit SQL in `backend/app/db/migrations/`, applied by `backend/app/db/migrate.py` and
tracked in `schema_migrations`. Migrations are immutable once applied — add a new file,
never edit an applied one.

Live tables (26 plus `schema_migrations`):

| Diagram store | Tables |
| --- | --- |
| Thesis Repository | `submissions`, `thesis_versions` |
| Reference Database (Crawled and Verified) | `document_references`, `reference_verifications`, `reference_crawler_papers`, `crossref_lookup_cache` |
| Evaluation Records | `parsed_documents`, `citations`, `claim_analysis_runs`, `claims`, `claim_evidence_results`, `rubric_scores`, `risk_assessments` |
| Expert Decision Log | `review_queue_items`, `expert_decisions` |
| Audit Trail | `audit_events` |
| Access | `users`, `student_supervisor_assignments` |
| AI configuration | `ai_provider_settings` |
| Feedback | `student_feedback` |
| Application navigation | `navigation_items` |
| Learning policy audit | `learning_policy_applications` |
| Shared second-brain research library | `research_library_papers`, `research_library_sources`, `research_library_reference_links` |
| Versioned second-brain paper content | `research_library_content_versions` |

**Naming divergence to know about:** the plan docs say `references` and
`reference_lookup_cache`; the database actually has `document_references` and
`crossref_lookup_cache`. The code uses the real names. See the divergence section in
`docs/database-plan.md`.

Advanced full-text semantic entailment, domain-specific factual databases, and model-based argument
quality evaluation remain future improvements. The current local heuristics intentionally
prefer uncertainty and human review over unsupported factual conclusions.

### 7. Feedback and Learning Layer

`backend/app/services/feedback/student.py`, `backend/app/services/supervisors/dashboard.py`;
routes `GET /api/students/{id}/feedback`, `GET /api/supervisors/{id}/dashboard`.
Table: `student_feedback`.

Feedback is generated when a supervisor records a decision, and states explicitly that
automated checks support review rather than replacing academic judgement.

The learning loop from the diagram feeds back into exactly two places — crawler source
priority and rubric scoring weights. It may adjust prioritization and scoring. **It must
never widen autonomous approval** for high-risk or low-confidence cases.

The dashboard exposes an expert-decision dataset with student names/emails omitted. The
safe MVP learning loop uses prior decisions only to increase the priority of future cases
that already require human review. `services/learning/policy.py` applies versioned policy
`priority-v1` after at least three decisions when reject/revision outcomes reach two-thirds;
`learning_policy_applications` records the evidence cutoff, counts, rate, and original/applied
priority for every scoring run. It cannot change rubric scores, risk bands, confidence,
uncertainty escalation, or auto-approval eligibility. Model retraining, crawler weighting,
rubric-weight tuning, and inattention pattern detection remain deferred.

## Data Flow Key

From the diagram legend. Keep these distinguishable in code, status values, and audit events.

| Flow | Meaning |
| --- | --- |
| Primary | Input → analysis → scoring → routing → storage |
| External API call | Crawler → academic databases |
| Auto-approval | Routing → storage, low risk + high confidence, decision logged |
| Risk / escalation | Routing → HITL, medium/high risk, low confidence, or conflict |
| Revision | HITL → student feedback |
| Feedback / learning loop | Layer 7 → crawler and rubric engine |

## Frontend Architecture

```text
frontend/src/
  App.tsx          session state, API handlers, shell, markdown modal
  pages/           Login, Dashboard, Student, Supervisor, Admin, Examiner, Coordinator
  components/      PageHeader, EmptyState, StatTile, RiskBadge, WorkflowSteps,
                   Modal, FlowRail, VerificationEvidenceSummary, ReviewQueueList,
                   ReviewDetailPanel, SupervisorDashboardPanel,
                   EvidenceWorkspacePanel, second-brain/ThesisKnowledgeGraphPanel
  components/student/  SubmissionsTable, SubmissionTimeline, NewSubmissionModal,
                   CurrentSubmissionCard, StudentDetailsPanel,
                   StudentFeedbackPanel, SubmissionStatusSummary,
                   AssignedSupervisorPanel
  api/             typed fetch wrappers per backend domain
  hooks/  types/  constants/  lib/
```

### Student submission ledger and cycle state

`lib/submissionFlow.ts` derives a submission's position in the AI Learning Cycle. It
stores nothing: stage comes from `submissions.status`, the revision count from the
`thesis_versions` ledger (`versions - 1`), and the review-round count from
`student_feedback` rows for that submission. There is deliberately no `stage` or
`revision_count` column — a second copy of that truth would drift from the records the
audit trail is built on.

- `buildSubmissionFlows()` returns one `SubmissionFlow` per submission: stage, version
  and revision counts, review rounds, next action, and a merged timeline of student
  uploads and supervisor decisions in the order they happened.
- `StudentPage` renders that as a table (one row per thesis), a four-step rail for the
  selected submission, and a revision history. Creating a submission happens in
  `NewSubmissionModal`, not inline on the page.
- `FlowRail` is shared: the supervisor's assigned-submission list draws the same rail and
  the same revision count, so both roles describe a draft's position with one vocabulary.
  Feedback is a per-student query and is not loaded on the supervisor screen, so the
  supervisor's rail reports stage and revisions only.

`GET /api/students/{id}/feedback` is loaded once at student sign-in — it returns every
submission's feedback, which is what populates the per-row review-round counts.

The application shell includes a responsive collapsible sidebar, top navbar, branded
VERILEARN logo, main content region, and footer. Sidebar records are loaded from
`navigation_items` through `GET /api/navigation/items`; the browser URL is synchronized
with each stored route. Admins manage labels, paths, page keys, roles, permissions, order,
and visibility at `/admin/menus` through `POST/PUT /api/navigation/items`. Page keys remain
an allow-listed frontend mapping: database content selects an implemented screen but never
injects executable frontend code.

Rules: workflow screens over marketing pages; supervisor views dense and scan-friendly;
every screen shows loading, empty, error, and success states; **uncertainty is displayed,
never hidden**; the flagged citation sits beside its verification evidence.

`index.css` carries the "Verification Ledger" design system: tokens plus the legacy
Bootstrap-style class vocabulary that older markup still uses. New components use Tailwind
utilities against the CSS variables (`var(--surface)`, `var(--line)`, `var(--signal)`), as
in `PageHeader`, `StatTile`, `SubmissionsTable`. The remaining `btn`/`card`/`row g-*`
classes are the older layer, not a pattern to copy.

## Cross-Cutting Rules

- Never overwrite a thesis version or prior analysis; create a new record.
- Every analysis output traces to one thesis version.
- Cache external lookups — API economy and auditability both.
- Uncertain, missing, low-confidence, or conflicting results are review-worthy. Never
  silently discard them.
- Audit every meaningful action: upload, parse, verify, route, decide.
- Never send full thesis content to external services without explicit design and
  documentation. Never log full thesis text.
- Parameterized SQL only. No string concatenation into queries.

## Commands

```bash
# backend/
uv sync && uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
uv run pytest

# frontend/
npm install && npm run dev
npm run build && npm run lint
```

Default DB: `postgresql://root@localhost:5432/verilearn` (override `DATABASE_URL`).
API docs: `/api/docs`. Health: `GET /api/health`.

## Docker

The whole stack also runs in containers. Copy `.env.example` to `.env` first if you want
optional crawler API keys; every value has a working default without it.

```bash
docker compose up --build                  # dev: hot reload on both tiers
docker compose --profile prod up --build   # prod-style SPA behind nginx
docker compose exec backend pytest         # test suite inside the container
```

| Service | Image / target | Port | Notes |
| --- | --- | --- | --- |
| `db` | `postgres:17-alpine` | 5432 | Healthchecked; `backend` waits on it. |
| `backend` | `backend/Dockerfile` (`dev`) | 8000 | `--reload`, source bind-mounted. Applies migrations on startup. |
| `frontend` | `frontend/Dockerfile` (`dev`) | 5173 | Vite + HMR; proxies `/api` to `backend`. |
| `frontend-prod` | `frontend/Dockerfile` (`prod`) | 8080 | `prod` profile only. Static build behind nginx. |

Two things worth knowing before editing the Docker setup:

- **The frontend build context is the repository root, not `frontend/`.**
  `frontend/src/main.tsx` imports `../../bootstrap/assets/css/material-dashboard.css`,
  which lives outside `frontend/`. The image mirrors the host layout as `/repo/frontend` +
  `/repo/bootstrap` so that relative import resolves the same way. Narrowing the context to
  `./frontend` breaks the build.
- **Docling is not installed in the image** (it pulls Torch — large and platform-sensitive).
  PDF/DOCX conversion records a failure and can be regenerated after adding
  `--extra document-conversion` to the Dockerfile.

Ports, database credentials, and crawler keys are all overridable via `.env` — see
`.env.example`. Named volumes hold Postgres data and backend storage (uploads and crawler
downloads), so both survive rebuilds. Integration tests inside the container use a separate
`verilearn_test` database via `TEST_DATABASE_URL`.

## Known Gaps

- Claim-evidence analysis (2.2) not implemented; relevance scoring is a coverage proxy.
- ACM Digital Library connector not implemented.
- Auth is an MVP demo surface, not production identity management.
- The knowledge-graph route has signed-session identity and resource scoping; most pre-existing
  backend routes still need equivalent authenticated-principal authorization.
- No frontend test framework (would require a new dependency).
- Duplicated `_get_rubric_score` / `_get_risk_assessment` SQL between
  `services/scoring/routing.py` and `services/review/queue.py`.
- `index.css` has not been migrated to Tailwind.
# Research paper second-brain collection

The repository includes an immutable 132-document Markdown corpus at `backend/second_brain_seed/paper_md`. `services/second_brain/markdown_papers.py` recursively indexes it with stable path-derived IDs and de-duplicates re-ingests of the same paper - the corpus holds 132 files but only 113 distinct papers, because several were converted twice under different filename conventions (spelled-out title, truncated underscored title, publisher id). Grouping is by whitespace-normalized content hash plus normalized title and year, where the title is only trusted as a key past eight words so shared journal banners ("Computers & Security", "Review") cannot fuse distinct papers. `app/scripts/dedupe_markdown_papers.py` is the matching one-off cleanup: it reports the losing variants and, with `--apply`, moves them to `storage/second-brain/duplicate-paper-md` rather than deleting them. Authenticated admins and supervisors can browse metadata at `GET /api/research-library/markdown-papers` and read escaped plain-text content at `GET /api/research-library/markdown-papers/{paper_id}`. The dedicated React route `/research-papers` provides search, year filtering, and a read-only viewer. Runtime-generated second-brain artifacts remain under `backend/storage/second-brain`; the bundled corpus is separate so Docker's storage volume does not mask it.
