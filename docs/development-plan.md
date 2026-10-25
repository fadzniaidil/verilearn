# VERILEARN Development Plan

## Purpose

This development plan turns the project plan into an implementation guide. It defines the stack, architecture direction, milestone order, quality checks, and improvement path needed to build VERILEARN into a working human-in-the-loop thesis verification system.

Primary source: `docs/project-plan.md`.

Architecture reference: `docs/verilearn-architecture-layers.jpeg`. The diagram names module 2.4 the **AI Reference Crawler Module (Automated Reference Verification)** and layer 3 the **Rubric Scoring Engine (AI Pre-Scoring)**. Development work should keep those names and the diagram's flow separation: primary data flow, external API call, auto-approval, risk escalation, revision, and feedback/learning loop.

## Development Goals

- Build a usable MVP for reference hallucination detection and supervisor review.
- Keep the system auditable, explainable, and safe for academic use.
- Preserve human review for medium-risk, high-risk, low-confidence, or conflicting cases.
- Keep frontend and backend independently runnable during development.
- Build simple foundations first, then improve verification depth, analytics, and model feedback.

## Technology Stack

### Frontend

- React.js
- Vite
- Tailwind CSS
- Target runtime: Node.js 26 where available

Frontend location:

- `frontend/`

Recommended frontend additions:

- TypeScript for safer API models and UI states.
- shadcn/ui for accessible workflow components.
- React Router for multi-screen navigation.
- TanStack Query or a small API client layer for backend calls.
- Playwright for end-to-end workflow testing.

### Backend

- FastAPI
- Python 3.12

Backend location:

- `backend/`

Recommended backend additions:

- Pydantic v2 for request and response schemas.
- Raw SQL data-access modules for persistence.
- Parameterized SQL queries to prevent injection.
- Hand-written migration scripts or a lightweight SQL migration tool.
- Pytest for backend tests.
- HTTPX for Crossref / DOI requests and API tests.
- Uvicorn for local development.

### Database and Storage

Preferred direction:

- Start with a simple local database for MVP development.
- Move to Postgres when schema and workflows stabilize.
- Consider Supabase or Neon only after authentication, hosting, and database workflow decisions are made.
- Use raw SQL instead of SQLAlchemy or another ORM.
- Keep SQL files and query modules readable, tested, and versioned.

Storage needs:

- Uploaded thesis drafts and versions.
- Parsed document artifacts.
- Citation and reference records.
- Reference verification cache.
- Rubric scores and risk assessments.
- Expert decisions and audit events.

## Proposed Repository Structure

```text
backend/
  app/
    main.py
    api/
      routes/
    core/
    models/
    schemas/
    db/
      queries/
      migrations/
    services/
      parsing/
      references/
      scoring/
      routing/
      review/
      feedback/
    tests/
  pyproject.toml

frontend/
  src/
    components/
    pages/
    routes/
    api/
    types/
    hooks/
    styles/
  package.json
  vite.config.*
  tailwind.config.*

docs/
  project-plan.md
  development-plan.md
```

## Core Development Principles

- Keep the first version boring and auditable.
- Store every thesis upload as a versioned record.
- Store analysis outputs against a specific thesis version.
- Keep parsing, reference verification, scoring, routing, review, and feedback as separate modules.
- Use raw SQL through focused data-access modules; do not introduce SQLAlchemy.
- Cache external reference verification results.
- Never silently discard uncertain verification output.
- Do not make high-risk academic decisions without human review.
- Prefer explicit risk explanations over opaque model output.

## MVP Milestones

### Milestone 1: Project Setup

Status: **Complete (verified 2026-08-16).**

Implementation evidence:

- FastAPI application factory, typed settings, `/api/health`, Pytest, and Uvicorn are in
  `backend/app/` and `backend/pyproject.toml`.
- React 19, TypeScript, Vite, and Tailwind CSS are configured in `frontend/`.
- The frontend application shell and typed API layer are implemented under
  `frontend/src/components/`, `frontend/src/api/`, and `frontend/src/hooks/`.
- `useHealthCheck` calls `/api/health` and exposes checking, connected, and offline UI states.
- Local run instructions are documented in the component READMEs and `ARCHITECTURE.md`.
  There is deliberately no container runtime: AI verification shells out to a local CLI
  (Claude Code or Codex), which needs a signed-in session on the machine running the backend.
- Verification: backend tests pass, frontend production build and lint pass, and the live
  frontend proxy reaches the backend health endpoint.

Goal:

- Establish runnable frontend and backend foundations.

Backend tasks:

- Create FastAPI app in `backend/`.
- Add health endpoint.
- Add basic project settings.
- Add test runner.

Frontend tasks:

- Create Vite React app in `frontend/`.
- Configure Tailwind CSS.
- Add basic app shell.
- Add API client placeholder.

Deliverables:

- Backend runs locally.
- Frontend runs locally.
- Basic health/API connectivity check.

Quality checks:

- Backend health endpoint test passes.
- Frontend build succeeds.

### Milestone 2: Submission and Upload Flow

Status: **Complete (verified 2026-08-16).**

Implementation evidence:

- `Submission` and immutable `ThesisVersion` records are implemented with raw SQL and
  returned through typed Pydantic schemas.
- `POST /api/submissions`, `POST /api/submissions/{id}/versions`, and
  `GET /api/submissions/{id}` implement creation, versioned upload, and detail retrieval.
- Uploads preserve file name, MIME type, byte size, status, creator, timestamp, storage path,
  and an audit event linked to the created version.
- The student workspace shows creation/upload progress, current status, version history,
  successful uploads, pending analysis, and readable failure messages.
- DOCX, PDF, TXT, and Markdown drafts are accepted up to 50 MB. Empty, oversized, and
  unsupported files are rejected without creating a thesis version.
- Per-submission locking serializes version allocation so concurrent uploads cannot overwrite
  a prior version or claim the same version number.

Quality verification:

- Integration coverage proves that re-upload creates version 2 while preserving version 1.
- Integration coverage checks upload metadata and one audit event per version.
- Rejected-upload coverage proves the submission remains a draft with no version record.

Goal:

- Let a student create a submission and upload a thesis draft.

Backend tasks:

- Define `Submission` and `ThesisVersion` models.
- Implement upload endpoint.
- Store file metadata and upload status.
- Create audit event for upload.

Frontend tasks:

- Build student upload screen.
- Build submission status screen.
- Show upload success, failure, and pending analysis states.

Deliverables:

- `POST /api/submissions`
- `POST /api/submissions/{id}/versions`
- `GET /api/submissions/{id}`
- Student upload UI.

Quality checks:

- Upload creates a new thesis version.
- Re-upload does not overwrite prior versions.
- Upload errors are visible to the student.

### Milestone 3: Citation Extraction and Text Processing

Goal:

- Extract citations, bibliography entries, and citation contexts from uploaded drafts.

Implementation status:

- DOCX-first parsing is implemented for the MVP.
- `POST /api/submissions/{id}/analyze` parses the current thesis version.
- `GET /api/submissions/{id}/analysis` returns stored parsing runs, citations, and references.
- Unsupported or failed parser output is stored with uncertainty flags for human review instead of being treated as final judgement.

Backend tasks:

- Add document parsing service.
- Start with one supported format, preferably DOCX for predictable text extraction.
- Extract citations and bibliography entries.
- Store parsed document artifacts.
- Mark uncertain parser output clearly.

Frontend tasks:

- Show analysis progress.
- Show extracted references in submission detail.

Deliverables:

- `ParsedDocument`
- `Citation`
- `Reference`
- Basic parsing service.

Quality checks:

- Parser handles a sample thesis document.
- Parser records uncertainty instead of failing silently.

### Milestone 4: AI Reference Crawler and Crossref / DOI Verification

Status: **Complete (Phase 3 review verified 2026-08-16).** Optional connectors now disable
cleanly when unconfigured or unavailable and never emit fabricated fallback papers. DOI
source failures retain per-source provenance and produce retryable/HITL-worthy evidence.

Goal:

- Verify references through the AI reference crawler, with Crossref / DOI as the primary source.

Implementation status:

- `POST /api/submissions/{id}/verify-references` verifies references from the latest parsed document.
- Verification results are stored as `ReferenceVerification` records and surfaced in `GET /api/submissions/{id}/analysis`.
- Crossref lookup responses are cached by DOI or bibliographic text to reduce repeated external calls.
- Each verification stores evidence JSON with lookup details and DOI/title/author/year match features.
- Missing, failed, uncertain, and conflicting matches are explicitly marked for human review.

Crawler source status:

| Source | Status | Configuration |
| --- | --- | --- |
| Crossref / DOI | Implemented, primary | No key required. |
| arXiv, OpenAlex, Unpaywall | Implemented, supporting | Open-access discovery and full-text resolution. |
| Scopus API | Implemented, optional | `SCOPUS_API_KEY`; source is skipped when unset. |
| IEEE Xplore | Implemented, optional | `IEEE_XPLORE_API_KEY`; source is skipped when unset. |
| Google Scholar | Implemented via SerpAPI, optional | `SERPAPI_API_KEY`. No official API — use the licensed search API, never direct scraping. |
| ACM Digital Library | Planned | No open public API. Add as a connector only if institutional access is confirmed. |

Backend tasks:

- Add reference verification service.
- Query Crossref / DOI as the primary verifier.
- Keep every additional source behind a configurable connector that degrades gracefully when its key is unset.
- Record the originating `source_db` on every crawled record.
- Match metadata by DOI, title, author, venue, and year.
- Store verification state and confidence.
- Cache external lookup results.

Frontend tasks:

- Show verification status per reference.
- Show matched metadata and confidence.
- Highlight missing, uncertain, and conflicting references.

Deliverables:

- `ReferenceVerification`
- Crossref connector.
- Verification cache.
- Verification evidence payload for audit and HITL review.

Quality checks:

- Verified references show source metadata.
- Missing DOI does not automatically mark a source fake.
- External API failure produces an uncertain or retryable state.

### Milestone 5: Rubric Scoring and Risk Routing

Status: **Complete (Phase 4 review verified 2026-08-16).** Tests cover every score band,
the confidence boundary, DOI/year conflicts, and uncertainty routing. The student detail UI
shows all four criteria, risk, confidence, explanation, and routing outcome.

Goal:

- Convert verification results into rubric scores and risk classes.

Implementation status:

- Rubric scoring is implemented for existence, credibility, relevance, and accuracy.
- `POST /api/submissions/{id}/score` creates a rubric score, risk assessment, and routing decision.
- Low-risk, high-confidence submissions can be auto-approved and logged.
- Medium-risk, high-risk, low-confidence, uncertain, or conflicting cases are routed to the review queue.
- Relevance scoring uses the latest claim-evidence analysis when available and falls back to citation/reference coverage when it has not run.

Backend tasks:

- Implement rubric scoring for existence, credibility, relevance, and accuracy.
- Implement risk classification.
- Implement decision routing.
- Create review queue items when needed.
- Store score explanations.

Frontend tasks:

- Show total score and criterion scores.
- Show risk level and explanation.
- Show routing state.

Deliverables:

- `RubricScore`
- `RiskAssessment`
- `ReviewQueueItem`
- Risk routing service.

Risk bands:

| Score | Risk | Routing |
| ---: | --- | --- |
| 0-8 | High | HITL review, priority |
| 9-14 | Medium | HITL review |
| 15-20 | Low | Auto-approve only if confidence is high |

Quality checks:

- Medium-risk routes to review.
- High-risk routes to priority review.
- Low-risk with low confidence routes to review.
- Conflicting signals route to review.

### Milestone 6: Supervisor HITL Review

Status: **Complete (Phase 5 review verified 2026-08-16).** Final decisions are row-locked,
cannot be replaced, require meaningful comments for rejection/revision, and become read-only
with visible decision history and override status.

Goal:

- Let supervisors review flagged submissions and record expert decisions.

Implementation status:

- Review queue endpoints are implemented.
- `GET /api/review-queue` lists pending and in-review queue items.
- `GET /api/review-queue/{id}` returns review details with parsed evidence, reference verification, rubric score, risk assessment, and prior decisions.
- `POST /api/review-queue/{id}/decision` records supervisor decisions.
- Rejection and revision-required decisions require comments.
- Expert decisions update submission and queue status and write audit events.

Backend tasks:

- Implement review queue endpoints.
- Implement expert decision endpoint.
- Store comments, overrides, decision type, and audit events.
- Support approve, reject, and revision required.

Frontend tasks:

- Build supervisor review queue.
- Build review detail screen.
- Show flagged content, verification evidence, rubric score, risk, confidence, and explanation.
- Build expert decision form.

Deliverables:

- `GET /api/review-queue`
- `GET /api/review-queue/{id}`
- `POST /api/review-queue/{id}/decision`
- Supervisor review UI.

Quality checks:

- Expert decisions are persisted.
- Decision comments are required for rejection or revision required.
- Audit trail records the decision.

### Milestone 7: Student Feedback

Status: **Complete (Phase 6 review verified 2026-08-16).** Feedback renders each flagged
reference, specific DOI/year issue, supporting evidence, individual revision actions,
decision status, date, and explicit human-authority wording.

Goal:

- Give students useful feedback for flagged references and revision work.

Implementation status:

- Student feedback records are generated when supervisors record expert decisions.
- `GET /api/students/{id}/feedback` returns feedback for a student.
- Feedback includes decision status, constructive summary, specific reference issues, evidence, and revision suggestions.
- Feedback explicitly states that automated checks support review and do not replace academic judgement.

Backend tasks:

- Generate feedback from verification results and expert decisions.
- Store feedback records.
- Keep feedback tone constructive.

Frontend tasks:

- Build student feedback screen.
- Show flagged issues, explanations, and revision suggestions.
- Show final decision status.

Deliverables:

- `StudentFeedback`
- `GET /api/students/{id}/feedback`
- Student feedback UI.

Quality checks:

- Feedback does not imply the AI is the final academic authority.
- Feedback references the specific citation or issue.

### Milestone 8: Supervisor Analytics and Improvement Loop

Status: **Complete for the safe MVP scope (Phase 7 review verified 2026-08-16).** Every
scoring run records an auditable `priority-v1` learning-policy application. A supervisor's
history can increase the priority of a case already routed to human review only after at
least three decisions and a two-thirds reject/revision rate. It never changes rubric scores,
risk bands, confidence thresholds, uncertainty escalation, or auto-approval eligibility.

Goal:

- Add useful analytics and prepare expert decisions for future model improvement.

Implementation status:

- `GET /api/supervisors/{id}/dashboard` is implemented.
- Dashboard data is derived from stored submissions, risk assessments, review queue items, expert decisions, and student feedback.
- Dashboard shows review workload, risk trends, decision outcomes, confidence by expert outcome, repeated issue patterns, and expert feedback data.
- Expert feedback dataset omits student names and exposes submission/risk/decision metadata for future evaluation work.

Backend tasks:

- Aggregate risk trends, review workload, and repeated issue patterns.
- Store expert decision data for evaluation.
- Track AI confidence against expert outcomes.

Frontend tasks:

- Build supervisor dashboard.
- Show risk trends, pending reviews, completed decisions, and common citation issues.

Deliverables:

- `GET /api/supervisors/{id}/dashboard`
- Analytics dashboard.
- Expert feedback dataset.

Quality checks:

- Dashboard data is derived from stored records.
- Analytics do not expose unauthorized student information.

## Backend Development Details

### Suggested Service Boundaries

- `submission_service`: creates submissions and thesis versions.
- `document_parser_service`: extracts text, citations, bibliography entries, and sections.
- `reference_crawler_service`: crawls academic databases and APIs for metadata, multi-source search, and open-access resolution.
- `reference_verification_service`: validates references through Crossref / DOI using crawler results.
- `rubric_scoring_service`: scores existence, credibility, relevance, and accuracy.
- `risk_routing_service`: classifies risk and routes cases.
- `review_service`: manages queue items and expert decisions.
- `feedback_service`: creates student-facing feedback.
- `audit_service`: records traceability events.

### Raw SQL Data-Access Direction

- Keep SQL in repository/data-access modules or `.sql` files, not scattered through route handlers.
- Use parameterized queries only.
- Return typed records that are converted into Pydantic response schemas.
- Keep schema migrations as explicit SQL scripts.
- Add tests for each important query path.
- Prefer clear table and column names over ORM-style abstractions.
- Treat SQL readability as part of auditability.

### Suggested API Flow

1. Student creates a submission.
2. Student uploads a thesis version.
3. Backend stores file metadata and audit event.
4. Student or system starts analysis.
5. Parser extracts citations and references.
6. Reference verifier verifies references.
7. Rubric scoring calculates scores.
8. Routing decides auto-approval or review queue.
9. Supervisor reviews flagged cases.
10. Student receives feedback.

### Backend Quality Rules

- Use typed Pydantic schemas for every public API.
- Return clear status codes.
- Keep API responses consistent.
- Add tests for scoring and routing before expanding verification complexity.
- Log external API failures without exposing sensitive thesis content.
- Use explicit statuses: pending, analyzing, completed, failed, review_required, approved, rejected, revision_required.

## Frontend Development Details

### Suggested Pages

- Student upload page.
- Student submission detail page.
- Student feedback page.
- Supervisor review queue page.
- Supervisor review detail page.
- Supervisor dashboard page.

### Suggested UI Components

- App shell and navigation.
- File upload control.
- Submission status badge.
- Risk badge.
- Score summary.
- Rubric score table.
- Reference verification table.
- Flagged issue panel.
- Expert decision form.
- Feedback card.
- Audit timeline.

### Frontend Quality Rules

- Build workflow screens first.
- Keep supervisor screens compact and scan-friendly.
- Show loading, empty, error, and success states.
- Use accessible labels for forms and buttons.
- Do not hide uncertainty; display unclear or conflicting results.
- Avoid marketing-style layouts in the application UI.

## Testing Strategy

### Backend Tests

Prioritize:

- Submission creation.
- Thesis version upload.
- Citation parsing fixtures.
- Crossref verification success, failure, and uncertain states.
- Rubric scoring.
- Risk routing.
- Expert decision persistence.
- Audit event creation.

### Frontend Tests

Prioritize:

- Upload flow.
- Submission status display.
- Review queue display.
- Review decision form.
- Student feedback display.

### End-to-End Tests

Critical flow:

1. Student uploads thesis draft.
2. Analysis produces a flagged reference.
3. Flagged item appears in supervisor queue.
4. Supervisor submits revision required.
5. Student sees feedback.

## Improvement Roadmap

### Near-Term Improvements

- Add robust DOCX parsing.
- Add PDF parsing after DOCX flow works.
- Add better citation style handling.
- Add reference matching confidence thresholds.
- Add manual supervisor overrides for rubric scores.
- Add audit timeline in supervisor review detail.

### Mid-Term Improvements

- Add more academic data sources to the crawler, in the diagram's order of intent: Scopus, IEEE Xplore, ACM Digital Library, Google Scholar.
- Add cross-source agreement scoring so conflicting sources escalate instead of silently picking a winner.
- Improve claim-evidence alignment with domain-specific semantic entailment after validating the deterministic MVP.
- Add inattention pattern detection across versions, kept distinct from hallucination detection.
- Add supervisor analytics.
- Add configurable routing thresholds.
- Add authentication and role-based access control.

### Long-Term Improvements

- Close the diagram's feedback/learning loop: route expert outcomes back into crawler source priority and rubric scoring weights.
- Use expert decisions to tune scoring.
- Track false positives and false negatives.
- Improve reference matching with richer similarity features.
- Add institutional integrations.
- Add model evaluation dashboards.

## Risk Management

| Risk | Development Response |
| --- | --- |
| False positives in citation verification | Preserve uncertainty, show evidence, route to HITL review. |
| Academic database API limits | Start with Crossref, cache results, add retry and fallback states. |
| Poor document parsing | Start with one format, add parser uncertainty, test with fixtures. |
| Over-reliance on AI | Require HITL review for non-low-risk or low-confidence cases. |
| Missing traceability | Add audit events for upload, analysis, routing, and expert decisions. |
| Student privacy issues | Avoid unnecessary external sharing and document API usage. |

## Definition of Done

A feature is done when:

- It matches `docs/project-plan.md` and this development plan.
- It preserves versioning, traceability, and HITL rules.
- Backend APIs have typed schemas and relevant tests.
- Frontend screens show loading, error, empty, and success states.
- Risk routing has been verified.
- Documentation is updated when scope, routes, schema, or workflow changes.

## Development Decisions

Resolved in the code as of 2026-10-08 (see `ARCHITECTURE.md`):

- Document formats: DOCX, PDF, TXT and Markdown are all accepted and analysed
  (`ALLOWED_THESIS_EXTENSIONS` in `services/submissions.py`).
- Database: PostgreSQL with raw parameterized SQL.
- Authentication: an MVP demo login with route-level authorization; production
  identity management is still a known gap.
- Low-risk auto-approval: enabled, only for low risk with high confidence, and
  logged as a `routing_decision` of `auto_approved`.
- File storage location: local disk under `backend/storage/` (uploads, crawler
  downloads, second-brain artifacts).

Still open:

- Confidence threshold for review routing: configurable (default 0.82) but not
  yet validated against expert verdicts.
- Available institutional academic database APIs (Scopus, IEEE Xplore, Springer
  Nature and SerpAPI are wired behind optional keys; ACM has no public API).
- File retention policy: how long uploads and analyses are kept is undecided.
