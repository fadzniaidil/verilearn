-- Run the Claude hallucination check automatically when a version is uploaded.
--
-- Until now a student uploaded a draft and then had to know to press a button
-- to have it checked. An unchecked draft looks exactly like a clean one on the
-- supervisor's side, which is the failure this product exists to prevent, so
-- the check now fires on upload and its progress is recorded here.
--
-- State lives on the version, not the submission: a verification run is about
-- one draft, and a resubmission must not overwrite what was found in the last
-- one.

ALTER TABLE thesis_versions
  ADD COLUMN IF NOT EXISTS verification_state TEXT NOT NULL DEFAULT 'not_started';

ALTER TABLE thesis_versions
  ADD COLUMN IF NOT EXISTS verification_started_at TIMESTAMPTZ NULL;

ALTER TABLE thesis_versions
  ADD COLUMN IF NOT EXISTS verification_finished_at TIMESTAMPTZ NULL;

-- What a student and supervisor are told when the check could not complete.
-- Never blank on a failure: "we could not check this" has to be sayable, or the
-- screen falls back to silence and silence reads as "nothing found".
ALTER TABLE thesis_versions
  ADD COLUMN IF NOT EXISTS verification_error TEXT NULL;

ALTER TABLE thesis_versions
  DROP CONSTRAINT IF EXISTS thesis_versions_verification_state_check;
ALTER TABLE thesis_versions
  ADD CONSTRAINT thesis_versions_verification_state_check
  CHECK (
    verification_state IN ('not_started', 'queued', 'running', 'complete', 'failed')
  );

CREATE INDEX IF NOT EXISTS thesis_versions_verification_state_idx
  ON thesis_versions (verification_state);

-- Versions uploaded before this change were never auto-checked. They keep
-- 'not_started', which is the truth: some were checked by hand through the
-- existing endpoints and some were not, and this column cannot tell them apart.
-- The analysis records themselves remain the authority on what actually ran.
