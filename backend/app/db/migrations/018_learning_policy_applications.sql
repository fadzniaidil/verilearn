CREATE TABLE learning_policy_applications (
  id TEXT PRIMARY KEY,
  risk_assessment_id TEXT NOT NULL UNIQUE REFERENCES risk_assessments(id),
  supervisor_id TEXT REFERENCES users(id),
  policy_version TEXT NOT NULL,
  decision_sample_count INTEGER NOT NULL CHECK (decision_sample_count >= 0),
  adverse_decision_count INTEGER NOT NULL CHECK (adverse_decision_count >= 0 AND adverse_decision_count <= decision_sample_count),
  adverse_rate DOUBLE PRECISION NOT NULL CHECK (adverse_rate >= 0 AND adverse_rate <= 1),
  original_priority TEXT NOT NULL,
  applied_priority TEXT NOT NULL,
  evidence_cutoff TIMESTAMPTZ,
  explanation TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX learning_policy_applications_supervisor_created_idx
  ON learning_policy_applications (supervisor_id, created_at DESC);
