-- Data-integrity hardening migration.
-- Additive only: adds a missing foreign key, missing CHECK constraints on
-- confidence/score/count columns, and missing indexes identified by an audit
-- against docs/database-plan.md. No columns, tables, or rows are dropped or
-- modified. All constraints were verified against live data before being
-- added (zero violating rows at audit time).

-- 1. Missing foreign key: submissions.current_version_id pointed at
--    thesis_versions but had no FK, so it could silently reference a
--    non-existent version.
ALTER TABLE submissions
ADD CONSTRAINT submissions_current_version_id_fkey
FOREIGN KEY (current_version_id) REFERENCES thesis_versions(id);

CREATE INDEX IF NOT EXISTS submissions_current_version_id_idx
ON submissions (current_version_id);

-- 2. Missing indexes on FK columns used for review-queue and feedback
--    traceability lookups by risk assessment.
CREATE INDEX IF NOT EXISTS expert_decisions_risk_assessment_id_idx
ON expert_decisions (risk_assessment_id);

CREATE INDEX IF NOT EXISTS student_feedback_risk_assessment_id_idx
ON student_feedback (risk_assessment_id);

-- 3. Confidence columns must be within the documented 0.0-1.0 range.
ALTER TABLE citations
ADD CONSTRAINT citations_extraction_confidence_range
CHECK (extraction_confidence >= 0 AND extraction_confidence <= 1);

ALTER TABLE document_references
ADD CONSTRAINT document_references_extraction_confidence_range
CHECK (extraction_confidence >= 0 AND extraction_confidence <= 1);

ALTER TABLE reference_verifications
ADD CONSTRAINT reference_verifications_confidence_range
CHECK (confidence >= 0 AND confidence <= 1);

ALTER TABLE risk_assessments
ADD CONSTRAINT risk_assessments_confidence_range
CHECK (confidence >= 0 AND confidence <= 1);

-- 4. Rubric total_score must equal the sum of the four 0-5 criteria
--    (existence, credibility, relevance, accuracy), not just fall in 0-20.
ALTER TABLE rubric_scores
ADD CONSTRAINT rubric_scores_total_matches_criteria
CHECK (
  total_score = existence_score + credibility_score + relevance_score + accuracy_score
);

-- 5. Non-negative count/index/size columns.
ALTER TABLE parsed_documents
ADD CONSTRAINT parsed_documents_paragraph_count_nonneg CHECK (paragraph_count >= 0),
ADD CONSTRAINT parsed_documents_citation_count_nonneg CHECK (citation_count >= 0),
ADD CONSTRAINT parsed_documents_reference_count_nonneg CHECK (reference_count >= 0);

ALTER TABLE citations
ADD CONSTRAINT citations_paragraph_index_nonneg CHECK (paragraph_index >= 0),
ADD CONSTRAINT citations_character_start_nonneg CHECK (character_start IS NULL OR character_start >= 0),
ADD CONSTRAINT citations_character_end_nonneg CHECK (character_end IS NULL OR character_end >= 0),
ADD CONSTRAINT citations_character_range_order CHECK (
  character_start IS NULL OR character_end IS NULL OR character_end >= character_start
);

ALTER TABLE document_references
ADD CONSTRAINT document_references_bibliography_index_nonneg CHECK (bibliography_index >= 0);

ALTER TABLE thesis_versions
ADD CONSTRAINT thesis_versions_version_number_positive CHECK (version_number >= 1),
ADD CONSTRAINT thesis_versions_file_size_nonneg CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0);

ALTER TABLE reference_crawler_papers
ADD CONSTRAINT reference_crawler_papers_file_size_nonneg CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0);

-- 6. Plausible publication-year bounds (nullable columns keep NULL allowed).
ALTER TABLE document_references
ADD CONSTRAINT document_references_publication_year_range
CHECK (publication_year IS NULL OR (publication_year BETWEEN 1400 AND 2100));

ALTER TABLE reference_verifications
ADD CONSTRAINT reference_verifications_matched_publication_year_range
CHECK (matched_publication_year IS NULL OR (matched_publication_year BETWEEN 1400 AND 2100));

ALTER TABLE reference_crawler_papers
ADD CONSTRAINT reference_crawler_papers_publication_year_range
CHECK (publication_year IS NULL OR (publication_year BETWEEN 1400 AND 2100));

-- 7. HTTP status codes recorded from the Crossref cache should look like
--    real status codes when present.
ALTER TABLE crossref_lookup_cache
ADD CONSTRAINT crossref_lookup_cache_status_code_range
CHECK (status_code IS NULL OR (status_code BETWEEN 100 AND 599));
