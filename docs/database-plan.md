# HITL-SVF Database Plan

## Purpose

This database plan defines the data model, storage rules, migration approach, and query guidance for HITL-SVF. It supports the MVP described in `docs/project-plan.md` and `docs/development-plan.md`.

The backend uses FastAPI with raw SQL. Do not use SQLAlchemy or another ORM unless the project decision changes.

## Database Goals

- Preserve every thesis upload as a versioned record.
- Keep analysis outputs traceable to one thesis version.
- Store citation, reference, reference verification, rubric, routing, feedback, and expert decision data.
- Keep enough evidence for supervisors to verify AI results.
- Maintain a complete audit trail.
- Support raw SQL queries that are explicit, parameterized, readable, and testable.

## Recommended MVP Database

Start with SQLite for early local development if speed matters, then move to Postgres when the workflow stabilizes.

Preferred production direction:

- Postgres

Reasons:

- Strong relational model for traceable academic records.
- Good indexing support.
- JSON support for reference verification payloads and analysis metadata.
- Compatible with Supabase or Neon if those are selected later.

Raw SQL rule:

- Keep schema migrations as explicit SQL scripts.
- Keep query files or query modules grouped by domain.
- Always use parameterized queries.
- Do not concatenate user input into SQL strings.

## Suggested Backend Database Layout

```text
backend/
  app/
    db/
      connection.py
      migrations/
        001_initial_schema.sql
        002_add_reference_cache.sql
      queries/
        submissions.sql
        thesis_versions.sql
        references.sql
        analysis.sql
        review_queue.sql
        feedback.sql
        audit.sql
```

If SQL is kept inside Python modules instead of `.sql` files, keep it isolated in `app/db/queries/` or repository-style modules. Route handlers should not contain large SQL blocks.

## Core Tables

### users

Stores shared user identity for students and supervisors.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | User identifier. |
| name | TEXT | Display name. |
| email | TEXT UNIQUE | Login or contact email. |
| role | TEXT | `student`, `supervisor`, `admin`. |
| created_at | TIMESTAMP | Creation time. |
| updated_at | TIMESTAMP | Last update time. |

Indexes:

- `users_email_idx`
- `users_role_idx`

### submissions

Represents a student's thesis submission record.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Submission identifier. |
| student_id | FK users.id | Owner student. |
| supervisor_id | FK users.id NULL | Assigned supervisor. |
| title | TEXT | Thesis title. |
| programme | TEXT NULL | Programme or department. |
| status | TEXT | `draft`, `uploaded`, `analyzing`, `review_required`, `approved`, `rejected`, `revision_required`. |
| current_version_id | FK thesis_versions.id NULL | Latest active version. |
| created_at | TIMESTAMP | Creation time. |
| updated_at | TIMESTAMP | Last update time. |

Indexes:

- `submissions_student_id_idx`
- `submissions_supervisor_id_idx`
- `submissions_status_idx`
- `submissions_created_at_idx`

### thesis_versions

Stores every uploaded draft version. Never overwrite prior versions.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Version identifier. |
| submission_id | FK submissions.id | Parent submission. |
| version_number | INTEGER | Starts at 1, increments per submission. |
| original_filename | TEXT | Uploaded filename. |
| file_path | TEXT | Local or object storage path. |
| file_mime_type | TEXT NULL | File type. |
| file_size_bytes | INTEGER NULL | Size. |
| upload_status | TEXT | `uploaded`, `failed`, `processing`. |
| uploaded_at | TIMESTAMP | Upload time. |
| created_by | FK users.id NULL | Uploader. |

Constraints:

- Unique `(submission_id, version_number)`.

Indexes:

- `thesis_versions_submission_id_idx`
- `thesis_versions_uploaded_at_idx`

### parsed_documents

Stores parser output and parser confidence for a thesis version.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Parsed document identifier. |
| thesis_version_id | FK thesis_versions.id | Source thesis version. |
| parser_name | TEXT | Parser implementation. |
| parser_version | TEXT NULL | Parser version. |
| document_text_path | TEXT NULL | Path to extracted text artifact. |
| parse_status | TEXT | `pending`, `completed`, `failed`, `uncertain`. |
| uncertainty_reason | TEXT NULL | Parser uncertainty. |
| metadata_json | JSON/TEXT | Sections, counts, parser metadata. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `parsed_documents_thesis_version_id_idx`
- `parsed_documents_parse_status_idx`

### citations

Stores in-text citations extracted from a parsed document.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Citation identifier. |
| parsed_document_id | FK parsed_documents.id | Parent parsed document. |
| raw_text | TEXT | Citation text as found. |
| citation_style | TEXT NULL | APA, IEEE, etc. if detected. |
| section_label | TEXT NULL | Thesis section. |
| paragraph_index | INTEGER NULL | Paragraph position. |
| character_start | INTEGER NULL | Text offset start. |
| character_end | INTEGER NULL | Text offset end. |
| reference_id | FK references.id NULL | Linked bibliography reference if matched. |
| confidence_score | REAL NULL | Link/extraction confidence. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `citations_parsed_document_id_idx`
- `citations_reference_id_idx`

### references

Stores bibliography references extracted from thesis drafts.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Reference identifier. |
| parsed_document_id | FK parsed_documents.id | Source parsed document. |
| raw_text | TEXT | Bibliography entry. |
| title | TEXT NULL | Parsed title. |
| authors_json | JSON/TEXT NULL | Parsed author list. |
| doi | TEXT NULL | DOI if present. |
| publication_year | INTEGER NULL | Year. |
| venue | TEXT NULL | Journal, conference, publisher. |
| extraction_confidence | REAL NULL | Parser confidence. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `references_parsed_document_id_idx`
- `references_doi_idx`
- `references_title_idx`

### reference_verifications

Stores verification results for each reference.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Verification identifier. |
| reference_id | FK references.id | Reference being checked. |
| source_name | TEXT | `crossref`, `doi`, etc. |
| status | TEXT | `verified`, `missing`, `uncertain`, `conflicting`, `failed`. |
| match_confidence | REAL | 0.0 to 1.0. |
| matched_title | TEXT NULL | Matched external title. |
| matched_doi | TEXT NULL | Matched DOI. |
| matched_authors_json | JSON/TEXT NULL | Matched authors. |
| matched_year | INTEGER NULL | Matched year. |
| matched_venue | TEXT NULL | Matched venue. |
| evidence_json | JSON/TEXT | Matching evidence and differences. |
| checked_at | TIMESTAMP | Verification time. |

Indexes:

- `reference_verifications_reference_id_idx`
- `reference_verifications_source_status_idx`
- `reference_verifications_checked_at_idx`

### reference_lookup_cache

Caches external API lookup results to reduce API calls and preserve evidence.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Cache identifier. |
| source_name | TEXT | `crossref`, `doi`, etc. |
| lookup_key | TEXT | DOI, normalized title, or request key. |
| request_url | TEXT NULL | External request URL without sensitive data. |
| response_status | INTEGER NULL | HTTP response status. |
| response_json | JSON/TEXT | Raw or normalized response payload. |
| cached_at | TIMESTAMP | Cache time. |
| expires_at | TIMESTAMP NULL | Optional expiry. |

Constraints:

- Unique `(source_name, lookup_key)`.

Indexes:

- `reference_lookup_cache_lookup_idx`
- `reference_lookup_cache_expires_at_idx`

### claims

Stores extracted claims for future claim-evidence analysis.

MVP note: this table can be created early but populated later.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Claim identifier. |
| parsed_document_id | FK parsed_documents.id | Source parsed document. |
| claim_text | TEXT | Extracted claim. |
| section_label | TEXT NULL | Thesis section. |
| paragraph_index | INTEGER NULL | Paragraph position. |
| extraction_confidence | REAL NULL | Extraction confidence. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `claims_parsed_document_id_idx`

### claim_evidence_results

Stores claim-evidence alignment results.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Result identifier. |
| claim_id | FK claims.id | Claim being checked. |
| citation_id | FK citations.id NULL | Related citation. |
| reference_id | FK references.id NULL | Related reference. |
| alignment_score | REAL NULL | Claim-evidence score. |
| status | TEXT | `supported`, `unsupported`, `uncertain`, `not_checked`. |
| explanation | TEXT NULL | Human-readable explanation. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `claim_evidence_results_claim_id_idx`
- `claim_evidence_results_status_idx`

### rubric_scores

Stores rubric scoring for a reference or submission version.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Score identifier. |
| thesis_version_id | FK thesis_versions.id | Source thesis version. |
| reference_id | FK references.id NULL | Optional per-reference score. |
| existence_score | INTEGER | 0-5. |
| credibility_score | INTEGER | 0-5. |
| relevance_score | INTEGER | 0-5. |
| accuracy_score | INTEGER | 0-5. |
| total_score | INTEGER | 0-20. |
| explanation | TEXT NULL | Score explanation. |
| created_at | TIMESTAMP | Creation time. |

Constraints:

- Check each criterion score between 0 and 5.
- Check total score between 0 and 20.

Indexes:

- `rubric_scores_thesis_version_id_idx`
- `rubric_scores_reference_id_idx`
- `rubric_scores_total_score_idx`

### risk_assessments

Stores AI preliminary risk classification and routing explanation.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Risk assessment identifier. |
| thesis_version_id | FK thesis_versions.id | Source thesis version. |
| risk_level | TEXT | `low`, `medium`, `high`. |
| confidence_score | REAL | 0.0 to 1.0. |
| routing_decision | TEXT | `auto_approved`, `review_required`, `priority_review`. |
| explanation | TEXT | Human-readable routing explanation. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `risk_assessments_thesis_version_id_idx`
- `risk_assessments_risk_level_idx`
- `risk_assessments_routing_decision_idx`

### review_queue_items

Stores supervisor review queue entries.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Queue item identifier. |
| submission_id | FK submissions.id | Submission. |
| thesis_version_id | FK thesis_versions.id | Version requiring review. |
| risk_assessment_id | FK risk_assessments.id | Related risk assessment. |
| assigned_supervisor_id | FK users.id NULL | Reviewer. |
| priority | TEXT | `normal`, `high`. |
| status | TEXT | `open`, `in_review`, `completed`, `cancelled`. |
| reason | TEXT | Why this entered review. |
| created_at | TIMESTAMP | Queue creation time. |
| updated_at | TIMESTAMP | Last update time. |

Indexes:

- `review_queue_items_status_idx`
- `review_queue_items_supervisor_status_idx`
- `review_queue_items_priority_idx`

### expert_decisions

Stores supervisor decisions and overrides.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Decision identifier. |
| review_queue_item_id | FK review_queue_items.id | Review item. |
| reviewer_id | FK users.id | Expert/supervisor. |
| decision | TEXT | `approve`, `reject`, `revision_required`. |
| comments | TEXT | Expert comments. |
| rubric_override_json | JSON/TEXT NULL | Optional score overrides. |
| decided_at | TIMESTAMP | Decision time. |

Indexes:

- `expert_decisions_review_queue_item_id_idx`
- `expert_decisions_reviewer_id_idx`
- `expert_decisions_decision_idx`

### student_feedback

Stores feedback generated for students after AI analysis or expert review.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Feedback identifier. |
| submission_id | FK submissions.id | Submission. |
| thesis_version_id | FK thesis_versions.id | Source thesis version. |
| expert_decision_id | FK expert_decisions.id NULL | Related expert decision. |
| feedback_type | TEXT | `ai_flag`, `expert_feedback`, `revision_guidance`. |
| message | TEXT | Student-facing message. |
| issue_reference_id | FK references.id NULL | Related reference. |
| issue_citation_id | FK citations.id NULL | Related citation. |
| created_at | TIMESTAMP | Creation time. |

Indexes:

- `student_feedback_submission_id_idx`
- `student_feedback_thesis_version_id_idx`
- `student_feedback_created_at_idx`

### audit_events

Stores full traceability for important system actions.

| Column | Type | Notes |
| --- | --- | --- |
| id | UUID / TEXT PK | Audit identifier. |
| actor_user_id | FK users.id NULL | User or system actor. |
| entity_type | TEXT | `submission`, `thesis_version`, `reference`, `risk_assessment`, etc. |
| entity_id | TEXT | ID of the affected entity. |
| action | TEXT | `created`, `uploaded`, `parsed`, `verified`, `routed`, `decided`, etc. |
| details_json | JSON/TEXT | Event details. |
| created_at | TIMESTAMP | Event time. |

Indexes:

- `audit_events_entity_idx`
- `audit_events_actor_user_id_idx`
- `audit_events_created_at_idx`
- `audit_events_action_idx`

## Relationship Summary

- One student has many submissions.
- One submission has many thesis versions.
- One thesis version has one or more parsed document records.
- One parsed document has many citations and references.
- One reference has many verification attempts.
- One thesis version has rubric scores and risk assessments.
- One risk assessment may create one review queue item.
- One review queue item may have one expert decision.
- One thesis version may have many student feedback records.
- All important actions create audit events.

## MVP Schema Priorities

Build these tables first:

1. `users`
2. `submissions`
3. `thesis_versions`
4. `parsed_documents`
5. `citations`
6. `references`
7. `reference_verifications`
8. `reference_lookup_cache`
9. `rubric_scores`
10. `risk_assessments`
11. `review_queue_items`
12. `expert_decisions`
13. `student_feedback`
14. `audit_events`

Defer these until claim analysis starts:

- `claims`
- `claim_evidence_results`

## Status Values

Use explicit status strings and validate them in application code or database constraints.

Submission status:

- `draft`
- `uploaded`
- `analyzing`
- `review_required`
- `approved`
- `rejected`
- `revision_required`

Reference verification status:

- `verified`
- `missing`
- `uncertain`
- `conflicting`
- `failed`

Risk level:

- `low`
- `medium`
- `high`

Routing decision:

- `auto_approved`
- `review_required`
- `priority_review`

Review queue status:

- `open`
- `in_review`
- `completed`
- `cancelled`

Expert decision:

- `approve`
- `reject`
- `revision_required`

## Query Guidance

### Create Thesis Version

The upload flow should:

1. Insert or update the `submissions` row.
2. Insert a new `thesis_versions` row with the next `version_number`.
3. Update `submissions.current_version_id`.
4. Insert an `audit_events` row.

All four operations should happen in one transaction.

### Start Analysis

The analysis flow should:

1. Update submission status to `analyzing`.
2. Insert parser output into `parsed_documents`.
3. Insert extracted `citations` and `references`.
4. Insert `reference_verifications`.
5. Insert `rubric_scores`.
6. Insert `risk_assessments`.
7. Insert `review_queue_items` when routing requires HITL review.
8. Insert audit events at meaningful stages.

Use transactions for each consistent stage. Long external API calls should not keep database transactions open.

### Supervisor Decision

The expert decision flow should:

1. Insert `expert_decisions`.
2. Update `review_queue_items.status` to `completed`.
3. Update `submissions.status` based on the decision.
4. Insert `student_feedback` if applicable.
5. Insert an `audit_events` row.

Use one transaction.

## Indexing Plan

MVP indexes should support:

- Student submission lookup.
- Supervisor review queue lookup.
- Submission status filtering.
- Reference DOI lookup.
- Reference verification status filtering.
- Risk level and routing decision filtering.
- Audit event lookup by entity and timestamp.

Do not over-index early. Add indexes when queries are known or slow.

## Migration Plan

Use explicit SQL migration files.

Suggested pattern:

```text
001_initial_schema.sql
002_reference_lookup_cache.sql
003_claim_analysis_tables.sql
004_feedback_indexes.sql
```

Migration rules:

- One migration should describe one meaningful schema change.
- Never edit a migration after it has been applied in a shared environment.
- Add rollback notes when a destructive migration is unavoidable.
- Keep seed data separate from schema migrations.

## Data Retention and Privacy

Open decisions:

- Where thesis files are stored.
- How long uploaded thesis drafts are retained.
- Whether external API requests can include full reference text only or broader thesis context.
- Whether student data must be anonymized for model improvement.

Initial privacy rules:

- Do not send full thesis content to external services unless explicitly approved.
- Store only necessary external lookup payloads.
- Avoid logging full thesis text.
- Keep feedback and decision access scoped by role.

## Reporting and Analytics Data

Supervisor analytics can be derived from:

- `submissions`
- `thesis_versions`
- `risk_assessments`
- `review_queue_items`
- `expert_decisions`
- `reference_verifications`
- `student_feedback`

Do not create analytics tables in the MVP unless query performance requires it. Start with SQL views or service-layer aggregation.

## Example Raw SQL Conventions

Use named parameters when supported by the database driver.

Example:

```sql
SELECT
  id,
  title,
  status,
  created_at
FROM submissions
WHERE student_id = :student_id
ORDER BY created_at DESC;
```

Avoid:

```python
sql = "SELECT * FROM submissions WHERE student_id = '" + student_id + "'"
```

## Open Database Decisions

- SQLite or Postgres for the first MVP implementation.
- Supabase, Neon, or plain managed Postgres for production.
- Whether authentication and row-level security are included in MVP.
- File storage location.
- Retention period for thesis files and reference verification cache.
- Exact confidence threshold for routing to human review.

