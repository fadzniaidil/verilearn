CREATE TABLE IF NOT EXISTS rubric_scores (
  id TEXT PRIMARY KEY,
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  existence_score INTEGER NOT NULL CHECK (existence_score BETWEEN 0 AND 5),
  credibility_score INTEGER NOT NULL CHECK (credibility_score BETWEEN 0 AND 5),
  relevance_score INTEGER NOT NULL CHECK (relevance_score BETWEEN 0 AND 5),
  accuracy_score INTEGER NOT NULL CHECK (accuracy_score BETWEEN 0 AND 5),
  total_score INTEGER NOT NULL CHECK (total_score BETWEEN 0 AND 20),
  explanation_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS rubric_scores_parsed_document_id_idx
  ON rubric_scores (parsed_document_id);
CREATE INDEX IF NOT EXISTS rubric_scores_thesis_version_id_idx
  ON rubric_scores (thesis_version_id);
CREATE INDEX IF NOT EXISTS rubric_scores_total_score_idx
  ON rubric_scores (total_score);

CREATE TABLE IF NOT EXISTS risk_assessments (
  id TEXT PRIMARY KEY,
  rubric_score_id TEXT NOT NULL REFERENCES rubric_scores(id),
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  risk_level TEXT NOT NULL CHECK (risk_level IN ('low', 'medium', 'high')),
  confidence NUMERIC(4,3) NOT NULL,
  routing_decision TEXT NOT NULL CHECK (
    routing_decision IN ('auto_approved', 'human_review_required')
  ),
  priority TEXT NOT NULL CHECK (priority IN ('normal', 'high')),
  explanation TEXT NOT NULL,
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS risk_assessments_rubric_score_id_idx
  ON risk_assessments (rubric_score_id);
CREATE INDEX IF NOT EXISTS risk_assessments_parsed_document_id_idx
  ON risk_assessments (parsed_document_id);
CREATE INDEX IF NOT EXISTS risk_assessments_risk_level_idx
  ON risk_assessments (risk_level);
CREATE INDEX IF NOT EXISTS risk_assessments_routing_decision_idx
  ON risk_assessments (routing_decision);

CREATE TABLE IF NOT EXISTS review_queue_items (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  risk_assessment_id TEXT NOT NULL REFERENCES risk_assessments(id),
  status TEXT NOT NULL CHECK (
    status IN ('pending', 'in_review', 'decided')
  ),
  priority TEXT NOT NULL CHECK (priority IN ('normal', 'high')),
  reason TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (submission_id, risk_assessment_id)
);

CREATE INDEX IF NOT EXISTS review_queue_items_submission_id_idx
  ON review_queue_items (submission_id);
CREATE INDEX IF NOT EXISTS review_queue_items_status_idx
  ON review_queue_items (status);
CREATE INDEX IF NOT EXISTS review_queue_items_priority_idx
  ON review_queue_items (priority);
