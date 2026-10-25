-- AI metadata check of each staged paper: does the PDF match the title, DOI and
-- year it was staged under? Advisory only - a human already approved or
-- uploaded the paper, and nothing is imported or rejected on this result.
-- `pending` until the check runs; `unavailable` when it cannot (no text layer,
-- no PDF library, no ready AI provider), which is never treated as a pass.
ALTER TABLE second_brain_staging
  ADD COLUMN IF NOT EXISTS ai_check_status TEXT NOT NULL DEFAULT 'pending'
    CHECK (ai_check_status IN ('pending', 'consistent', 'uncertain', 'mismatch', 'unavailable')),
  ADD COLUMN IF NOT EXISTS ai_check_json JSONB NULL,
  ADD COLUMN IF NOT EXISTS ai_checked_at TIMESTAMPTZ NULL;
