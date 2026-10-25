-- Record the threshold that produced each routing decision.
--
-- Auto-approval is the one place this system acts without a human, and the value
-- that decides it - HIGH_CONFIDENCE_THRESHOLD - lived only in code. A risk
-- assessment audited a year later said "low risk, auto_approved" but not what
-- "high confidence" meant on the day it was written, so the decision could not
-- be reconstructed after the constant changed.
--
-- Existing rows keep NULL rather than being backfilled with today's value:
-- inventing provenance for decisions made under an unknown threshold would be
-- worse than admitting it is unknown.

ALTER TABLE risk_assessments
  ADD COLUMN IF NOT EXISTS high_confidence_threshold NUMERIC(4, 3);

COMMENT ON COLUMN risk_assessments.high_confidence_threshold IS
  'Confidence threshold in force when this assessment was routed. NULL for rows written before provenance was recorded.';
