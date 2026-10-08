-- Per-reference human verdicts: what the supervisor actually agreed with.
--
-- The AI records a verdict per reference; the expert records one per submission.
-- Nothing stored which of the AI's reference-level assertions the supervisor
-- accepted, so four of the nine success metrics in docs/project-plan.md could
-- not be computed at all - percentage of fabricated references detected, false
-- positive rate on valid references, agreement between AI risk classification
-- and expert decisions, and repeated-mistake reduction across versions. The
-- learning loop was capped for the same reason: services/learning/policy.py can
-- only read decision_type counts, because no finer signal existed.
--
-- This table closes that gap at the grain the AI operates on.
--
-- Design rules, following the ones this schema already keeps:
--
--   * Insert-only. A verdict belongs to one expert decision; a later decision
--     writes new rows and never edits earlier ones, so the record of what was
--     believed at each round survives.
--   * Optional. A supervisor may record a submission decision without triaging
--     every reference. Forcing per-reference review on a 100-entry bibliography
--     would make review slower, and review time is itself a success metric.
--   * Absence is NOT agreement. There is no default verdict. A reference with
--     no row was not confirmed by a human, and any metric built on this table
--     must treat it that way - inferring agreement from silence would
--     manufacture exactly the false confidence this framework exists to prevent.
--   * The verdict points at the specific reference_verifications row it judges,
--     so "the supervisor disagreed" is always attached to a particular claim by
--     a particular source, not to the reference in general.

CREATE TABLE IF NOT EXISTS reference_review_verdicts (
  id TEXT PRIMARY KEY,
  expert_decision_id TEXT NOT NULL REFERENCES expert_decisions(id) ON DELETE CASCADE,
  reference_id TEXT NOT NULL REFERENCES document_references(id) ON DELETE CASCADE,
  -- The exact assertion being judged. Nullable: a supervisor may record a
  -- verdict on a reference that carries no verification row at all, which is
  -- itself worth knowing.
  reference_verification_id TEXT REFERENCES reference_verifications(id) ON DELETE SET NULL,
  -- What the automated check said, copied at the time of judgement. The
  -- verification rows are immutable, but a later run adds new ones; freezing the
  -- assessed status here keeps "what did the supervisor actually respond to"
  -- answerable without reconstructing the state of the pipeline that day.
  assessed_source TEXT,
  assessed_status TEXT,
  verdict TEXT NOT NULL CHECK (verdict IN ('agree', 'disagree', 'unsure')),
  note TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  -- One verdict per reference per decision. A supervisor revising their view
  -- within a single decision replaces it; across decisions, both survive.
  UNIQUE (expert_decision_id, reference_id)
);

CREATE INDEX IF NOT EXISTS reference_review_verdicts_reference_id_idx
  ON reference_review_verdicts (reference_id);

CREATE INDEX IF NOT EXISTS reference_review_verdicts_verdict_idx
  ON reference_review_verdicts (verdict);

CREATE INDEX IF NOT EXISTS reference_review_verdicts_created_at_idx
  ON reference_review_verdicts (created_at);
