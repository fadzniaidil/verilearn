CREATE TABLE IF NOT EXISTS student_feedback (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES users(id),
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  expert_decision_id TEXT NULL REFERENCES expert_decisions(id),
  risk_assessment_id TEXT NULL REFERENCES risk_assessments(id),
  decision_status TEXT NOT NULL CHECK (
    decision_status IN ('approved', 'rejected', 'revision_required')
  ),
  summary TEXT NOT NULL,
  issues_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  revision_suggestions_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS student_feedback_student_id_idx
  ON student_feedback (student_id);
CREATE INDEX IF NOT EXISTS student_feedback_submission_id_idx
  ON student_feedback (submission_id);
CREATE INDEX IF NOT EXISTS student_feedback_expert_decision_id_idx
  ON student_feedback (expert_decision_id);
CREATE INDEX IF NOT EXISTS student_feedback_decision_status_idx
  ON student_feedback (decision_status);
CREATE INDEX IF NOT EXISTS student_feedback_created_at_idx
  ON student_feedback (created_at);
