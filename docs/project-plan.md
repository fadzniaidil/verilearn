# VERILEARN Project Plan

## Project Overview

Full framework title: **VERILEARN (AI Learning Cycle): AI Hallucination vs Student Inattention Detection Framework with AI Reference Crawler and Human-in-the-Loop Verification**.

Framework purpose: ensure academic integrity by detecting AI hallucinations and student inattention in thesis writing through a hybrid AI-human approach with automated reference verification.

VERILEARN is an AI hallucination and student inattention detection framework for reviewing FYP thesis drafts or AI-assisted academic writing. The system combines automated citation and claim verification with human-in-the-loop supervisor review. Its goal is to protect academic integrity by detecting fake citations, weak evidence, unsupported claims, semantic inconsistencies, and behavioral patterns that suggest careless or inattentive writing.

The framework must separate two different failure modes rather than treating every problem as one:

- AI hallucination: fabricated or non-existent sources, invented metadata, and unsupported factual claims.
- Student inattention: careless citation behavior, repeated formatting or metadata mistakes, and issues left unrevised across versions.

Reference architecture diagram: `docs/verilearn-architecture-layers.jpeg`.
AI Learning Cycle diagram: `docs/verilearn-ai-learning-cycle.jpeg`.

## The VERILEARN AI Learning Cycle

VERILEARN is presented to its users as a six-stage loop, not as a pipeline that
ends in a verdict. Every submission travels the loop, and a revision re-enters
it at stage 1. Diagram: `docs/verilearn-ai-learning-cycle.jpeg`.

| # | Stage | What happens | Backed by layer |
| --- | --- | --- | --- |
| 1 | Student Submission | Upload draft, attach references, complete the AI-use checklist. | 1. Input Layer |
| 2 | AI Verification | Check citation patterns, detect evidence risks, generate feedback prompts. | 2.1-2.3 AI Detection and Analysis |
| 3 | Reference Crawler and Verification | Verify source existence, check DOI and database records, assess source reliability. | 2.4 AI Reference Crawler |
| 4 | Risk Routing | High risk to supervisor review, medium risk to guided verification, low risk to student revision. | 3. Rubric Scoring + 4. Decision Routing |
| 5 | Human (Supervisor) Review | Review flagged cases, validate evidence quality, guide revision decisions. | 5. Human-in-the-Loop Layer |
| 6 | Student Reflection and Revision | Review feedback, revise claims and sources, submit an improved draft. | 7. Feedback and Learning Layer |

The centre of the cycle is the feedback loop: stage 6 feeds a new version back
into stage 1, and the decisions recorded at stage 5 tune what stages 2-4 flag
next time. Layer 6 (Data Management and Storage) is the substrate the whole
loop writes to, which is why it does not appear as a stage of its own.

The cycle is the product narrative; the seven layers below remain the technical
model. Neither replaces the other - a stage names what the user is doing, a
layer names where the code lives.

The framework is organized into seven implementation layers:

1. Input Layer
2. AI Detection and Analysis Layer
3. Rubric Scoring Engine
4. Decision Routing
5. Human-in-the-Loop Review Layer
6. Data Management and Storage Layer
7. Feedback and Learning Layer

## Data Flow Key

The architecture diagram defines these flows. Implementation should keep them distinguishable in code, status values, and audit events.

| Flow | Direction | Meaning |
| --- | --- | --- |
| Primary data flow | Input to analysis to scoring to routing to storage | Normal submission processing path. |
| External data / API call | Reference crawler to academic databases and APIs | Outbound metadata lookup and open-access resolution. |
| Auto-approval flow | Decision routing to storage | Low risk with high confidence, stored with a logged decision. |
| Risk / escalation flow | Decision routing to HITL layer | Medium risk, high risk, low confidence, or conflicting signals. |
| Revision flow | HITL layer to student feedback | Reject or revision-required outcomes returned to the student. |
| Feedback / learning loop | Layer 7 back into the crawler and rubric scoring engine | Expert decisions and observed patterns tune future crawling and scoring. |

Component classes in the diagram:

- AI / automated components: layers 2, 3, and the routing logic in layer 4.
- Human-in-the-loop components: layer 5 expert validation and expert decision.
- Data / storage components: layer 6.
- Decision / routing components: layer 4.

## Technology Stack

Target frontend stack:

- React.js
- Vite
- Tailwind CSS
- Bootstrap / Material Dashboard assets for role dashboards and workflow screens
- Node.js 26 where available

Target backend stack:

- FastAPI
- Python 3.12
- Raw SQL for persistence; do not use SQLAlchemy or another ORM unless this decision is later changed.

Development notes:

- The frontend should live in `frontend/`.
- The backend should live in `backend/`.
- Keep frontend and backend independently runnable during development.
- Expose backend APIs under `/api/...` and consume them from the React frontend.
- Use Node.js 26 as the preferred frontend runtime target; if unavailable locally, use the closest compatible active Node.js version until Node.js 26 is installed.
- Use Python 3.12 for backend virtual environments and dependency management.
- Keep SQL explicit and auditable with parameterized queries, migration scripts, and clear repository/data-access modules.

## Objectives

- Detect hallucinated or invalid academic references in student thesis drafts.
- Distinguish AI hallucination from student inattention so feedback and routing address the right cause.
- Crawl and cross-check references across multiple academic databases and APIs rather than a single source.
- Analyze claim-evidence alignment, argument consistency, citation quality, and factual reliability.
- Automatically verify references using trusted academic sources and APIs.
- Assign risk scores that help prioritize expert review.
- Route low-risk submissions for automatic approval and medium/high-risk submissions for supervisor review.
- Store all decisions, rubric scores, references, and audit records for traceability.
- Provide feedback to students and dashboards for supervisors.
- Improve future detection through expert decisions and inattention pattern analysis.

## Scope

### In Scope

- Thesis draft upload and version tracking.
- Citation extraction and text segmentation.
- Reference metadata verification.
- Preliminary risk classification.
- Rubric-based scoring for reference quality.
- Supervisor review queue and expert validation interface.
- Decision outcomes: approve, reject, or revision required.
- Student feedback and supervisor analytics dashboard.
- Evaluation records, audit trail, and expert decision logs.

### Out of Scope for Initial MVP

- Full plagiarism detection.
- Automated grading of complete thesis quality.
- Real-time collaborative document editing.
- Deep integration with university student information systems.
- Fully autonomous rejection without human review for high-risk cases.

## Proposed System Architecture

### 1. Input Layer

Students submit FYP thesis drafts or AI-assisted academic content through the frontend. Each upload should be stored as a new version so supervisors can compare changes over time.

Key features:

- Student authentication or identity capture.
- MVP role-aware login with student, supervisor, admin, examiner, and programme coordinator profiles.
- Thesis draft upload with DOCX, PDF, text, and Markdown review-copy support.
- Uploaded thesis/work files are converted into versioned Markdown review artifacts for student-readable review.
- Searchable PDFs should use their embedded text layer when at least 85% of pages are readable; mark this path and any missing pages for human review because figures and layout can be omitted.
- If a scanned originality-report wrapper precedes a sufficiently readable thesis section, extract only the thesis section and explicitly flag omitted report pages and unreadable thesis pages for supervisor review.
- PDFs without sufficient embedded text should use Docling for layout extraction and OCR. DOCX uses `python-docx`.
- Bound Docling OCR to 100 PDF pages and 600 seconds by default; defer larger or timed-out files to supervisor review with an explicit conversion failure.
- PDF Docling conversion should run on CPU unless the deployment GPU stack is explicitly validated.
- Submission metadata such as title, student name, supervisor, programme, and version.
- Upload status and analysis progress.

Deliverables:

- Upload form.
- Role-specific pages and permission-gated navigation.
- Markdown review view for each uploaded thesis version.
- Markdown parser engine and conversion warnings stored per thesis version for auditability.
- Submission record.
- Versioned thesis repository entry.

### 1.1 Role-Aware Access Layer

The MVP now includes a lightweight login surface for workflow testing. It is not production identity management yet; it provides role profiles and permission-gated pages so the system can be evaluated from each user perspective.

Login sets a signed HttpOnly session cookie for authenticated thesis knowledge-graph access.
The graph is limited to a student's own thesis, a supervisor's assigned thesis, or a thesis
already routed for examiner review. This protection must be extended to older routes before
the login layer is considered production-ready.

Initial roles:

| Role | Primary Page | Main Permissions |
| --- | --- | --- |
| Student | Student Page | Create submissions, upload thesis versions, run analysis, view feedback. |
| Supervisor | Supervisor Page | View review queue, inspect evidence, record expert decisions, view supervisor analytics. |
| Admin | Admin Page | Manage role vocabulary, assign students to supervisors, permission policy, system settings, and audit views. |
| Examiner | Examiner Page | Read-only review of routed evidence and rubric outcomes. |
| Programme Coordinator | Coordinator Page | Monitor workload and reporting signals without making academic decisions. |

Permission design:

- Pages must be permission-gated in the frontend.
- Backend APIs should keep role and permission vocabulary explicit so production authentication can later replace the MVP demo login.
- Each student must have at least one active supervisor assignment before a submission can be created.
- Supervisors may exist with zero assigned students.
- Admin users can assign students to supervisors through the student-supervisor assignment workflow.
- Only supervisors or explicitly authorized expert roles should record academic decisions.
- Admin, coordinator, and examiner views must not become autonomous academic judgement paths.

### 2. AI Detection and Analysis Layer

This layer performs automated analysis before any human review. It contains five main modules.

#### 2.1 Hallucination Detection Engine

Responsibilities:

- Detect fake or suspicious citations.
- Identify semantic inconsistencies.
- Check factual claims against available source evidence.

Output:

- Hallucination indicators.
- Suspicious citation list.
- Factuality warnings.

#### 2.2 Argument and Claim Analysis

MVP implementation status (2026-08-16): implemented as a local deterministic analyzer with
an optional, explicitly enabled structured LLM assessment of claim/reference evidence.
Runs are immutable and tied to a parsed thesis version. It extracts factual, quantitative,
causal, and comparative claims; aligns nearby citations with bibliography and verification
records; records support/factuality uncertainty; estimates argument strength; and flags
possible logical conflicts for human review. The LLM receives bounded claim and citation/
reference metadata rather than full thesis content, cannot erase deterministic uncertainty,
and cannot make final decisions. Advanced full-text semantic entailment remains deferred.
Administrators configure OpenAI, Anthropic Claude, or Ollama Cloud through an admin-only
setup panel. Ollama Cloud uses its direct authenticated API and structured JSON responses. API
keys are encrypted at rest and never returned to the browser or written to audit details.

Hallucination detection follows an ingestion-first grounding policy. AI claim assessment runs
only when the research library contains relevant extracted paper text. The model must cite
retrieved evidence identifiers, and missing evidence produces an unverified/human-review result
rather than an automated hallucination accusation.

Responsibilities:

- Extract major claims from thesis sections.
- Match claims with nearby citations or evidence.
- Estimate argument strength and logical consistency.

Output:

- Claim-evidence alignment score.
- Unsupported claim warnings.
- Argument consistency notes.

#### 2.3 Citation and Text Processing

Responsibilities:

- Extract citations and bibliography entries.
- Segment thesis text into sections, paragraphs, claims, and citation contexts.
- Apply NLP preprocessing.

Output:

- Parsed citation list.
- Bibliography entries.
- Citation-to-text mappings.
- Preprocessed thesis sections.

#### 2.4 AI Reference Crawler Module (Automated Reference Verification)

Responsibilities:

- Metadata crawling: retrieve source metadata from configured academic databases and APIs.
- Multi-source search: query more than one source when a single source cannot confirm a reference.
- Similarity matching: match references by title, author, DOI, venue, and publication year.
- Existence validation: confirm whether the cited source actually exists and is indexed.

Target sources:

| Source | Status | Notes |
| --- | --- | --- |
| Crossref / DOI | Implemented, primary verifier | Default and first source for MVP verification and routing. |
| Scopus API | Implemented, optional | Requires an institutional API key; disabled when no key is configured. |
| IEEE Xplore | Implemented, optional | Requires an API key; disabled when no key is configured. |
| Google Scholar | Implemented via SerpAPI, optional | No official API. Use a licensed search API only; do not scrape Google Scholar directly. |
| ACM Digital Library | Planned | No open public API. Treat as a later connector, and mark unresolved entries as review-worthy rather than guessing. |
| arXiv, OpenAlex, Unpaywall | Implemented, supporting | Open-access discovery, DOI enrichment, and full-text resolution. |

Output:

- Verified reference metadata.
- Existence status.
- Similarity match confidence.
- Crawled source record with the originating database and open-access status.

Crawler design rules:

- The crawler supports verification and supervisor evidence gathering. It never issues an academic judgement on its own.
- Every crawl result records which source produced it so supervisors can weigh source authority.
- Optional sources degrade gracefully: a missing API key disables that source instead of failing the whole verification run.
- Paywalled, restricted, or unresolvable sources are marked unavailable and review-worthy.
- Sci-Hub or any access-bypass source must not be integrated.
- Cache crawl results to limit API usage and preserve evidence for audit.

MVP implementation note:

- The initial verifier is Crossref / DOI first.
- Each verification stores evidence JSON, match features, confidence, and uncertainty flags for supervisor review.
- Missing, low-confidence, conflicting, or failed verification results remain review-worthy and must not become final academic judgement.
- The backend route is `POST /api/submissions/{id}/verify-references`.
- A crawler support API now exists at `/api/v1/crawl` for Crossref/DOI lookup, arXiv and OpenAlex open-access search, optional Scopus/IEEE/SerpAPI-backed search, Unpaywall OA resolution, and open-access PDF download/indexing. Its stored metadata supports supervisor evidence gathering and does not replace the Crossref verification/routing workflow.
- For a submission reference that Crossref cannot confirm, the automatic run searches Crossref and OpenAlex for a similar public metadata candidate and records it for supervisor review. A candidate is never a confirmation or an automatic Second Brain ingest.
- Crawler search defaults to full-text-only results where a downloadable open-access PDF can be resolved; clients can set `full_text_only` to `false` when they also want abstract or landing-page candidates.
- Sci-Hub or access-bypass sources must not be integrated; paywalled or restricted sources should be marked as unavailable/review-worthy instead of bypassed.

#### 2.5 AI Preliminary Risk Classification

Responsibilities:

- Combine hallucination, citation, claim, verification, and rubric signals.
- Produce risk score, confidence score, and explanation.

Risk classes:

- Low risk
- Medium risk
- High risk

Output:

- Risk classification.
- Confidence score.
- Explanation for routing.

### 3. Rubric Scoring Engine (AI Pre-Scoring)

The rubric scoring engine assigns a structured pre-score from 0 to 20. It is explicitly a pre-score: it prioritizes and explains review work, and a supervisor can override it. It is never the final academic mark.

Suggested rubric:

| Criterion | Score Range | Description |
| --- | ---: | --- |
| Existence | 0-5 | Whether the cited source exists and can be matched reliably. |
| Credibility | 0-5 | Whether the source is indexed, reputable, and academically appropriate. |
| Relevance | 0-5 | Whether the source supports the cited claim or surrounding text. |
| Accuracy | 0-5 | Whether citation metadata and quoted/paraphrased claims are accurate. |

Risk bands:

| Total Score | Risk Level | Routing |
| ---: | --- | --- |
| 0-8 | High risk | Send to HITL review queue. |
| 9-14 | Medium risk | Send to HITL review queue. |
| 15-20 | Low risk | Auto-approve only if confidence is high. |

Deliverables:

- Rubric scoring logic.
- Score explanation per criterion.
- Storage of rubric results per submission and per reference.

### 4. Decision Routing

Decision routing determines whether a submission is automatically approved or sent to expert review.

Rules:

- Low risk and high confidence: auto-approve and store result.
- Low risk with low confidence: send to HITL review queue.
- Medium risk: send to HITL review queue.
- High risk: send to HITL review queue and mark as priority.
- Conflicting verification or model results: send to HITL review queue.

Deliverables:

- Routing service.
- Review queue creation.
- Auto-approval logging.
- Risk escalation flags.

### 5. Human-in-the-Loop Layer

Supervisors or subject matter experts review flagged submissions and references.

Expert validation interface features:

- Review flagged content.
- Check source existence.
- Verify credibility and indexing.
- Assess relevance to the student's claim.
- Validate factual accuracy.
- Apply or adjust rubric scoring.
- Add decision comments.

Expert decision outcomes:

- Approve
- Reject
- Revision required

Deliverables:

- Supervisor review dashboard.
- Flagged reference and claim review view.
- Decision form.
- Expert decision log.

### 6. Data Management and Storage Layer

The storage layer keeps the system traceable and auditable.

Data stores:

- Thesis Repository: all uploaded thesis drafts and versions.
- Reference Database (Crawled and Verified): crawled and verified references, metadata, indexing information, source database, and open-access status.
- Evaluation Records: rubric scores, risk scores, and AI results.
- Expert Decision Log: expert feedback, decisions, comments, and overrides.
- Audit Trail: full traceability of all verification steps.

Deliverables:

- Database schema.
- Versioned submission model.
- Reference verification model.
- Evaluation and decision models.
- Audit event model.

### 7. Feedback and Learning Layer

This layer closes the loop for students, supervisors, and model improvement.

Student feedback:

- Explanation of flagged issues.
- Revision suggestions.
- Reflection prompts.

Supervisor dashboard:

- Analytics and statistics.
- Student progress.
- Risk trends.
- Review workload.

Model improvement (AI learning loop):

- Learn from expert decisions to improve future predictions.
- Track recurring false positives and false negatives.
- Feed results back into two places specifically: the reference crawler (source priority, matching thresholds) and the rubric scoring engine (criterion weights, routing thresholds).
- Improvement must adjust prioritization and scoring only. It must never widen autonomous approval for high-risk or low-confidence cases.
- Current safe MVP implementation: versioned policy `priority-v1` uses at least three
  supervisor decisions and a two-thirds reject/revision rate to raise only the review
  priority of future cases already routed to a human. Every application is persisted;
  scores, risk bands, confidence gates, and auto-approval eligibility remain unchanged.

Inattention pattern detection:

- Detect careless citation behavior.
- Identify repeated unsupported claims.
- Track repeated formatting or metadata mistakes.
- Flag patterns across submission versions.

Deliverables:

- Student feedback screen.
- Supervisor analytics dashboard.
- Expert feedback dataset.
- Inattention pattern reports.

Future second-brain integration note:

- A second-brain / Karpathy-style LLM wiki may be integrated later over Markdown thesis artifacts, supervisor decisions, and verified reference metadata.
- The wiki should improve retrieval, explanation, and review support while preserving human-in-the-loop authority for uncertain or risky cases.

## Implementation Phases

### Phase 1: Foundation and MVP Input Flow

Goals:

- Establish backend and frontend structure.
- Implement thesis upload and submission records.
- Store uploaded drafts and basic metadata.

Tasks:

- Define database schema for users, submissions, thesis versions, and files.
- Build upload API.
- Build student upload UI.
- Add basic submission status tracking.
- Create placeholder analysis pipeline.

Deliverables:

- Working upload flow.
- Stored thesis version records.
- Basic submission dashboard.

### Phase 2: Citation Extraction and Text Processing

Goals:

- Parse thesis drafts and extract citations, bibliography entries, and section text.

Tasks:

- Add document parsing for supported file types.
- Implement citation extraction.
- Segment text into sections and paragraphs.
- Link in-text citations to bibliography entries where possible.
- Store parsed citation and text artifacts.

Deliverables:

- Citation extraction service.
- Parsed citation records.
- Text segmentation output.

### Phase 3: Reference Crawling and Verification

Goals:

- Verify citations against academic databases and APIs through the AI reference crawler.

Tasks:

- Integrate Crossref / DOI lookup first.
- Add configurable connectors for other sources (Scopus, IEEE Xplore, Google Scholar via a licensed search API, ACM Digital Library when available).
- Add open-access discovery and resolution (arXiv, OpenAlex, Unpaywall).
- Implement metadata similarity matching.
- Store verified metadata, source database, and match confidence.
- Mark references as verified, uncertain, missing, conflicting, or failed.

Deliverables:

- AI reference crawler module.
- Verification result model.
- Reference database of crawled and verified sources.

### Phase 4: Risk Scoring and Decision Routing

Goals:

- Score submissions and route them based on risk.

Tasks:

- Implement rubric scoring.
- Add preliminary risk classification.
- Generate explanations for scores.
- Build decision routing service.
- Auto-approve low-risk, high-confidence submissions.
- Queue medium/high-risk submissions for review.

Deliverables:

- Rubric scoring engine.
- Risk classifier.
- Decision router.
- Review queue.

### Phase 5: HITL Supervisor Review

Goals:

- Allow experts to validate, override, and decide flagged cases.

Tasks:

- Build supervisor queue.
- Build expert validation interface.
- Display flagged references, claims, source metadata, and AI explanations.
- Add approve, reject, and revision-required decisions.
- Store expert comments and decision audit events.

Deliverables:

- Supervisor review dashboard.
- Expert decision workflow.
- Decision log and audit trail.

### Phase 6: Feedback and Analytics

Goals:

- Provide useful feedback to students and supervisors.

Tasks:

- Build student feedback view.
- Generate issue explanations and revision suggestions.
- Build supervisor analytics dashboard.
- Track risk trends, common citation issues, and student progress.
- Add inattention pattern reports.

Deliverables:

- Student feedback interface.
- Supervisor analytics.
- Pattern detection reports.

### Phase 7: Model Improvement Loop

Goals:

- Use expert decisions to improve the automated analysis pipeline.

Tasks:

- Store expert decisions as training/evaluation data.
- Track model confidence against expert outcomes.
- Create model evaluation reports.
- Add feedback loop for tuning thresholds and scoring weights.
- Identify false positives and false negatives.

Deliverables:

- Expert feedback dataset.
- Evaluation metrics dashboard.
- Threshold tuning process.

## Suggested MVP

The first usable MVP should focus on reference hallucination detection and human review.

MVP features:

- Student thesis upload.
- Citation and bibliography extraction.
- Crossref / DOI reference verification.
- Basic rubric scoring.
- Risk classification.
- Supervisor review queue.
- Expert decision workflow.
- Student feedback for flagged references.

Deferred features:

- Multi-source verification beyond Crossref.
- Advanced model-based claim entailment and domain-specific factual verification.
- Advanced inattention pattern detection.
- Model retraining loop.
- Deep analytics dashboard.

## Data Model Draft

Suggested core entities:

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

## API Draft

Suggested endpoints:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/auth/login` | Authenticate by username/password and return role permissions. |
| POST | `/api/admin/student-supervisor-assignments` | Assign a student to a supervisor. |
| GET | `/api/navigation/items` | List database-backed navigation items by role. |
| POST | `/api/navigation/items` | Create a navigation item for the application shell. |
| PUT | `/api/navigation/items/{id}` | Update a navigation item, including visibility and ordering. |
| POST | `/api/submissions` | Create a thesis submission. |
| POST | `/api/submissions/{id}/versions` | Upload a new thesis version. |
| GET | `/api/submissions/{id}` | View submission details. |
| POST | `/api/submissions/{id}/analyze` | Start AI analysis. |
| GET | `/api/submissions/{id}/analysis` | Retrieve analysis results. |
| POST | `/api/submissions/{id}/verify-references` | Verify extracted references with Crossref / DOI metadata. |
| POST | `/api/v1/crawl/search` | Search supported academic metadata and OA sources, preferring full-text PDF results by default. |
| GET | `/api/v1/crawl/doi` | Resolve a DOI through Crossref, OpenAlex, and Unpaywall for crawler-assisted metadata/OA lookup. |
| POST | `/api/v1/crawl/download` | Download a confirmed or discoverable open-access PDF and index its metadata in the project database. |
| GET | `/api/review-queue` | List flagged submissions for supervisors. |
| GET | `/api/review-queue/{id}` | View review item details. |
| POST | `/api/review-queue/{id}/decision` | Submit expert decision. |
| GET | `/api/students/{id}/feedback` | View student feedback. |
| GET | `/api/supervisors/{id}/dashboard` | View supervisor analytics. |
| GET | `/api/supervisors/{id}/submissions/{submission_id}/evidence-workspace` | View the assigned submission's version-scoped claim and reference evidence. |
| GET | `/api/submissions/{id}/knowledge-graph` | View the authenticated user's authorized thesis relationship graph. |
| GET | `/api/admin/research-library/candidates` | List stored crawler records available for curated ingestion. |
| GET | `/api/admin/research-library/papers` | List curated shared-library papers and DOI link counts. |
| POST | `/api/admin/research-library/ingest` | Promote a crawler record into the shared second brain with admin audit provenance. |
| POST | `/api/admin/research-library/papers/{paper_id}/content` | Copy and convert an existing local crawler PDF into versioned second-brain storage. |
| GET | `/api/admin/research-library/papers/{paper_id}/content/{artifact_id}/markdown` | Download an authenticated extracted Markdown artifact. |
| GET | `/api/research-library/papers` | List safe ingested-paper metadata for authenticated admins and supervisors. |

## Success Metrics

- Citation extraction accuracy.
- Reference verification precision and recall.
- Percentage of fake or invalid references detected.
- False positive rate for valid references.
- Average supervisor review time per flagged submission.
- Percentage of low-risk submissions correctly auto-approved.
- Student revision completion rate.
- Reduction in repeated citation mistakes across thesis versions.
- Agreement rate between AI risk classification and expert decisions.

## Key Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Academic database API limits | Verification may be incomplete. | Start with Crossref and cache all results. |
| False positives in citation matching | Valid references may be flagged. | Use confidence thresholds and HITL review. |
| Poor document parsing quality | Citations may be missed. | Support clear file formats first and log parser uncertainty. |
| Over-reliance on AI decisions | Academic fairness risk. | Require human review for medium/high-risk cases. |
| Incomplete auditability | Decisions may be hard to justify. | Store every analysis, score, decision, and override. |
| Privacy concerns | Student work must be protected. | Apply access control and minimize external sharing. |

## Recommended Development Order

1. Create the data schema and upload workflow.
2. Build document parsing and citation extraction.
3. Integrate Crossref / DOI verification.
4. Implement rubric scoring and risk classification.
5. Build supervisor HITL review queue.
6. Add student feedback.
7. Add analytics and learning loop.

## Open Decisions

- Which document formats should be supported first: DOCX, PDF, or both?
- Which academic database APIs are available through institutional access?
- Should student uploads require authentication in the MVP?
- Should low-risk auto-approval be enabled immediately or only after validation data is collected?
- What confidence threshold should trigger human review?
- How should expert overrides be weighted in future model improvement?
# Shared research-papers page

Admins and supervisors can browse the repository's ingested Markdown-paper corpus from the dedicated `/research-papers` page. The supporting read-only APIs are `GET /api/research-library/markdown-papers` and `GET /api/research-library/markdown-papers/{paper_id}`, plus `GET /api/research-library/markdown-papers/{paper_id}/pdf` for the original PDF when the vault holds one. This catalogue supports human research and review; it does not make academic judgements.
