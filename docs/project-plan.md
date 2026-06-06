# HITL-SVF Project Plan

## Project Overview

HITL-SVF is an AI hallucination and student inattention detection framework for reviewing FYP thesis drafts or AI-assisted academic writing. The system combines automated citation and claim verification with human-in-the-loop supervisor review. Its goal is to protect academic integrity by detecting fake citations, weak evidence, unsupported claims, semantic inconsistencies, and behavioral patterns that suggest careless or inattentive writing.

The framework is organized into seven layers:

1. Input Layer
2. AI Detection and Analysis Layer
3. Rubric Scoring Engine
4. Decision Routing
5. Human-in-the-Loop Review Layer
6. Data Management and Storage Layer
7. Feedback and Learning Layer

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
- Analyze claim-evidence alignment, argument consistency, citation quality, and factual reliability.
- Automatically crawl and verify references using trusted academic sources and APIs.
- Assign risk scores that help prioritize expert review.
- Route low-risk submissions for automatic approval and medium/high-risk submissions for supervisor review.
- Store all decisions, rubric scores, references, and audit records for traceability.
- Provide feedback to students and dashboards for supervisors.
- Improve future detection through expert decisions and inattention pattern analysis.

## Scope

### In Scope

- Thesis draft upload and version tracking.
- Citation extraction and text segmentation.
- Reference metadata crawling and verification.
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
- Document Markdown conversion should use Docling for supported thesis formats such as PDF and DOCX.
- PDF conversion should run Docling on CPU unless the deployment GPU stack is explicitly validated.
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

#### 2.4 AI Reference Crawler Module

Responsibilities:

- Crawl reference metadata.
- Search multiple academic sources.
- Match references by title, author, DOI, venue, and publication year.
- Validate source existence and indexing status.

Target sources:

- Crossref / DOI
- Scopus API
- IEEE Xplore
- ACM Digital Library
- Google Scholar

Output:

- Verified reference metadata.
- Existence status.
- Similarity match confidence.
- Indexing source list.

MVP implementation note:

- The initial crawler is Crossref / DOI first.
- Scopus, IEEE Xplore, ACM Digital Library, and Google Scholar are represented as planned but disabled sources until API access and usage rules are configured.
- Each verification stores crawler evidence, match features, searched sources, disabled sources, indexed sources, confidence, and uncertainty flags for supervisor review.
- Missing, low-confidence, conflicting, or failed crawler results remain review-worthy and must not become final academic judgement.
- The explicit backend crawler route is `POST /api/submissions/{id}/crawl-references`; `POST /api/submissions/{id}/verify-references` remains available as a compatibility alias.
- Cron-oriented crawler jobs use `POST /api/crawler/jobs`, `GET /api/crawler/items`, `GET /api/crawler/jobs/{job_id}`, and `GET /api/crawler/artifacts/{artifact_id}/markdown`.
- Crawler jobs store metadata crawl results, per-source search results, similarity signals, existence validation, optional open-PDF artifacts, and Markdown conversion state.
- Downloading is limited to openly reachable PDF URLs exposed by compliant source metadata or approved API responses; the crawler must not bypass paywalls or scrape sources against their terms.

#### 2.5 AI Preliminary Risk Classification

Responsibilities:

- Combine hallucination, citation, claim, crawler, and rubric signals.
- Produce risk score, confidence score, and explanation.

Risk classes:

- Low risk
- Medium risk
- High risk

Output:

- Risk classification.
- Confidence score.
- Explanation for routing.

### 3. Rubric Scoring Engine

The rubric scoring engine assigns a structured pre-score from 0 to 20.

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
- Conflicting crawler or model results: send to HITL review queue.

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

- Thesis Repository: uploaded thesis drafts and versions.
- Reference Database: crawled and verified references, metadata, and indexing information.
- Evaluation Records: rubric scores, AI results, and risk scores.
- Expert Decision Log: supervisor decisions, comments, and overrides.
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

Model improvement:

- Learn from expert decisions.
- Track recurring false positives and false negatives.
- Improve future prediction quality.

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

### Phase 3: Reference Crawler and Verification

Goals:

- Verify citations against academic databases and APIs.

Tasks:

- Integrate Crossref / DOI lookup first.
- Add configurable connectors for other sources.
- Implement metadata similarity matching.
- Store verified metadata and match confidence.
- Mark references as verified, uncertain, missing, or conflicting.

Deliverables:

- Reference crawler module.
- Verification result model.
- Reference database.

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

- Multi-source crawler beyond Crossref.
- Full claim-evidence analysis.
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
| POST | `/api/submissions` | Create a thesis submission. |
| POST | `/api/submissions/{id}/versions` | Upload a new thesis version. |
| GET | `/api/submissions/{id}` | View submission details. |
| POST | `/api/submissions/{id}/analyze` | Start AI analysis. |
| GET | `/api/submissions/{id}/analysis` | Retrieve analysis results. |
| POST | `/api/submissions/{id}/crawl-references` | Run the AI Reference Crawler for extracted references. |
| POST | `/api/crawler/jobs` | Run a cron-friendly crawler job over supplied references. |
| GET | `/api/crawler/items` | List crawled papers/research papers for HITL review. |
| GET | `/api/crawler/jobs/{job_id}` | Retrieve stored crawler results for HITL review. |
| GET | `/api/crawler/artifacts/{artifact_id}/markdown` | Retrieve converted crawler artifact Markdown. |
| GET | `/api/review-queue` | List flagged submissions for supervisors. |
| GET | `/api/review-queue/{id}` | View review item details. |
| POST | `/api/review-queue/{id}/decision` | Submit expert decision. |
| GET | `/api/students/{id}/feedback` | View student feedback. |
| GET | `/api/supervisors/{id}/dashboard` | View supervisor analytics. |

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
