-- Turn second_brain_staging into the provenance ledger for every paper that
-- enters the vault through VERILEARN, not only AI-crawl candidates.
--
-- A manual upload has no submission, no cited reference, and may have no DOI
-- or source URL, so those columns become optional. `source_kind` says how the
-- paper arrived; `review_kind` says what human review it had - a crawl
-- candidate was approved by a supervisor, an upload was chosen by its
-- uploader. Papers already in the vault before VERILEARN have no row at all;
-- the ledger shows them as pre-existing rather than inventing a history.
ALTER TABLE second_brain_staging
  ALTER COLUMN doi DROP NOT NULL,
  ALTER COLUMN submission_id DROP NOT NULL,
  ALTER COLUMN reference_id DROP NOT NULL,
  ALTER COLUMN source_url DROP NOT NULL,
  ADD COLUMN IF NOT EXISTS source_kind TEXT NOT NULL DEFAULT 'crawl'
    CHECK (source_kind IN ('crawl', 'manual_upload')),
  ADD COLUMN IF NOT EXISTS review_kind TEXT NOT NULL DEFAULT 'human_approval'
    CHECK (review_kind IN ('human_approval', 'human_upload')),
  ADD COLUMN IF NOT EXISTS original_filename TEXT NULL,
  ADD COLUMN IF NOT EXISTS year INTEGER NULL;

-- The same file uploaded twice is one paper, DOI or not.
CREATE UNIQUE INDEX IF NOT EXISTS second_brain_staging_sha256_idx
  ON second_brain_staging (sha256);
