-- What the vault's `import-staged` step reported for each staged paper.
--
-- The vault tooling never touches this database. It writes
-- `<staging id>.result.json` beside the manifest, and VERILEARN copies that
-- here (services/second_brain/staging.py: sync_import_results). `failed` is
-- retryable on the vault side, so it is recorded in the result JSON while the
-- row stays 'staged'; only 'imported' and 'rejected' change the status.
ALTER TABLE second_brain_staging
  ADD COLUMN IF NOT EXISTS import_result_json JSONB NULL,
  ADD COLUMN IF NOT EXISTS import_checked_at TIMESTAMPTZ NULL;
