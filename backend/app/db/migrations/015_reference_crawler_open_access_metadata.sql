ALTER TABLE reference_crawler_papers
ADD COLUMN IF NOT EXISTS oa_status TEXT NULL,
ADD COLUMN IF NOT EXISTS license TEXT NULL,
ADD COLUMN IF NOT EXISTS landing_page_url TEXT NULL,
ADD COLUMN IF NOT EXISTS evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS reference_crawler_papers_oa_status_idx
  ON reference_crawler_papers (oa_status);

CREATE INDEX IF NOT EXISTS reference_crawler_papers_evidence_gin_idx
  ON reference_crawler_papers USING GIN (evidence_json);
