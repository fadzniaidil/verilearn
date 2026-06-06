# MEMORY.md

## Stable Project Context

The repository is for HITL-SVF: an AI hallucination vs student inattention detection framework with an AI reference crawler and human-in-the-loop verification.

The project plan lives at `docs/project-plan.md` and is currently the main source of truth.

The repo currently has early scaffolding only:

- `backend/`
- `frontend/`
- `docs/project-plan.md`
- `AGENTS.md`
- `MEMORY.md`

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
- Default local database: PostgreSQL at `postgresql://root@localhost:5432/hitl_svf`
- Docling document conversion is an optional backend extra named `document-conversion`; keep default installs able to run without it on Intel macOS.

Local environment observed on 2026-06-02:

- Node.js: `v22.22.2`
- Python: `3.12.2`

## Product Intent

HITL-SVF helps review FYP thesis drafts or AI-assisted academic writing. It detects fake citations, weak or unsupported claims, semantic inconsistency, and careless citation behavior. It should help supervisors make better decisions, not replace them.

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

- Multi-source crawler beyond Crossref.
- Full claim-evidence analysis.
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
- Conflicting crawler, model, or rubric results go to human review.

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
- Role pages currently include Student, Supervisor, Admin, Examiner, and Coordinator views.
- The auth implementation is a demo workflow profile layer for development, not production identity management.
- Students must have at least one active supervisor assignment before creating a submission.
- Supervisors may exist with zero students.
- Admins can assign students to supervisors with `POST /api/admin/student-supervisor-assignments`.
- Student-supervisor relationships are stored in `student_supervisor_assignments`.
- Thesis version uploads now create Markdown review artifacts stored on `thesis_versions` as `markdown_path`, `markdown_status`, `markdown_engine`, `markdown_warnings`, and `markdown_error`.
- Students can review uploaded work through the generated Markdown copy; the original upload remains the audit source.
- Existing versions can generate Markdown on demand with `POST /api/submissions/{submission_id}/versions/{version_id}/markdown`.
- Markdown review conversion now uses Docling for supported document formats such as PDF and DOCX; OpenDataLoader and `pypdf` were removed from the Markdown review pipeline on 2026-06-05.
- Docling PDF Markdown conversion is forced to CPU because the local environment hit CUDA `no kernel image is available for execution on the device` errors during PDF conversion.
- Future plan: integrate a second-brain / Karpathy-style LLM wiki over Markdown artifacts, review decisions, and reference metadata for improved retrieval and explanation while preserving HITL authority.
- Milestone 3 citation extraction still uses `python-docx` for DOCX parsing, while Markdown review-copy conversion uses Docling.
- Parsed document runs are stored against thesis versions and are not overwritten by later analysis.
- Parser uncertainty is explicit through flags such as `unsupported_document_format`, `bibliography_not_detected`, `no_citations_detected`, and `docx_parse_error`.
- Reference rows use the database table name `document_references` to avoid the PostgreSQL `REFERENCES` keyword while preserving the domain vocabulary `Reference` in schemas/UI.
- Milestone 4 verifies extracted references against Crossref using DOI lookup when a DOI exists and bibliographic lookup otherwise.
- Crossref lookup responses are cached in `crossref_lookup_cache`; each verification still creates a `reference_verifications` record for auditability.
- The AI Reference Crawler module is currently Crossref-first and stores `reference_verifications.evidence_json` with searched sources, disabled planned sources, indexed sources, and DOI/title/author/year match features.
- `POST /api/submissions/{id}/crawl-references` is the explicit crawler API; `POST /api/submissions/{id}/verify-references` remains available as a compatibility alias.
- `POST /api/crawler/jobs` is the cron-friendly crawler job API for supplied references; `GET /api/crawler/jobs/{job_id}` exposes stored crawler items, source results, and artifacts for HITL review.
- `GET /api/crawler/items` lists crawled papers/research papers across jobs and supports `job_id`, `review_status`, `status`, and `limit` query filters.
- `GET /api/crawler/artifacts/{artifact_id}/markdown` returns converted Markdown for downloaded crawler PDFs when conversion succeeds.
- Crawler job persistence uses `crawler_jobs`, `crawler_items`, `crawler_source_results`, and `crawler_artifacts`.
- Scopus, IEEE Xplore, ACM Digital Library, and Google Scholar are planned but disabled until API access and usage rules are configured.
- PDF downloads must be limited to openly reachable URLs from compliant metadata/API responses; do not bypass paywalls or scrape prohibited sources.
- Verification states include `verified`, `not_found`, `uncertain`, `conflict`, and `lookup_failed`; anything except high-confidence `verified` remains review-worthy.
- Milestone 5 stores `rubric_scores`, `risk_assessments`, and `review_queue_items`.
- `POST /api/submissions/{id}/score` scores the latest parsed document and routes the submission.
- Relevance scoring is currently a limited MVP proxy based on citation/reference coverage and carries `limited_relevance_analysis` so future sessions remember this is not claim-evidence analysis.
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

## Important Product Constraints

- Do not make the system fully autonomous for high-risk academic decisions.
- Preserve thesis upload versions and audit history.
- Store expert decisions, comments, overrides, and timestamps.
- Use raw SQL for database persistence and keep queries parameterized, explicit, and auditable.
- Cache reference crawler results where possible.
- External academic APIs may have limits, so start with Crossref / DOI.
- Protect student data and avoid unnecessary external sharing of full thesis content.
- Every project change should be logged in `.logs/<YYYY-MM-DD>_<changes>.md` with changed files, summary, verification, and notes.
- Logs are insert-only: create a new log file for new changes instead of editing previous log files.

## Open Decisions

- How to replace MVP demo login with production authentication, password/session handling, and backend authorization enforcement.
- Whether low-risk auto-approval should be enabled immediately or only after validation data is collected.
- What confidence threshold should trigger HITL review.
- Which institutional academic database APIs are actually available.
- How expert overrides should influence future scoring or model improvement.
