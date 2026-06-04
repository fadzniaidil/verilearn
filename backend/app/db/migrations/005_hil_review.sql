CREATE TABLE IF NOT EXISTS expert_decisions (
  id TEXT PRIMARY KEY,
  review_queue_item_id TEXT NOT NULL REFERENCES review_queue_items(id),
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  risk_assessment_id TEXT NOT NULL REFERENCES risk_assessments(id),
  supervisor_id TEXT NULL REFERENCES users(id),
  decision_type TEXT NOT NULL CHECK (
    decision_type IN ('approve', 'reject', 'revision_required')
  ),
  comments TEXT NOT NULL,
  overrides_routing BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS expert_decisions_review_queue_item_id_idx
  ON expert_decisions (review_queue_item_id);
CREATE INDEX IF NOT EXISTS expert_decisions_submission_id_idx
  ON expert_decisions (submission_id);
CREATE INDEX IF NOT EXISTS expert_decisions_supervisor_id_idx
  ON expert_decisions (supervisor_id);
CREATE INDEX IF NOT EXISTS expert_decisions_decision_type_idx
  ON expert_decisions (decision_type);
CREATE INDEX IF NOT EXISTS expert_decisions_created_at_idx
  ON expert_decisions (created_at);
