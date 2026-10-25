-- AI paper search, phases 2-3 (docs/ai-crawler-plan.md): a supervisor approves
-- shortlisted papers, VERILEARN downloads only those with a legal open-access
-- copy and stages them for the vault's own `import-staged`.
--
-- `ai_crawl` is its own source kind so the ledger can tell a paper found by a
-- topic search apart from one recommended while checking a thesis reference
-- (`crawl`). Its review is still `human_approval`: nothing is staged without a
-- person approving that exact candidate.
ALTER TABLE second_brain_staging DROP CONSTRAINT IF EXISTS second_brain_staging_source_kind_check;
ALTER TABLE second_brain_staging
  ADD CONSTRAINT second_brain_staging_source_kind_check
    CHECK (source_kind IN ('crawl', 'manual_upload', 'ai_crawl'));

ALTER TABLE second_brain_staging
  ADD COLUMN IF NOT EXISTS crawl_candidate_id TEXT NULL
    REFERENCES paper_crawl_candidates(id) ON DELETE SET NULL;

ALTER TABLE paper_crawl_candidates
  ADD COLUMN IF NOT EXISTS staging_id TEXT NULL REFERENCES second_brain_staging(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS error TEXT NULL;

-- 'staging' while approved papers are being downloaded.
ALTER TABLE paper_crawl_jobs DROP CONSTRAINT IF EXISTS paper_crawl_jobs_status_check;
ALTER TABLE paper_crawl_jobs
  ADD CONSTRAINT paper_crawl_jobs_status_check
    CHECK (status IN ('queued', 'searching', 'screening', 'ready', 'staging', 'failed'));
