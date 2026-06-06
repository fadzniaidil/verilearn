CREATE TABLE IF NOT EXISTS crawler_jobs (
  id TEXT PRIMARY KEY,
  requested_by_user_id TEXT NULL REFERENCES users(id),
  trigger_source TEXT NOT NULL CHECK (trigger_source IN ('manual', 'cron')),
  status TEXT NOT NULL CHECK (
    status IN ('running', 'review_required', 'completed', 'failed')
  ),
  requested_sources_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  request_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  download_pdfs BOOLEAN NOT NULL DEFAULT FALSE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  completed_at TIMESTAMPTZ NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS crawler_jobs_status_idx
ON crawler_jobs (status);

CREATE INDEX IF NOT EXISTS crawler_jobs_trigger_source_idx
ON crawler_jobs (trigger_source);

CREATE TABLE IF NOT EXISTS crawler_items (
  id TEXT PRIMARY KEY,
  job_id TEXT NOT NULL REFERENCES crawler_jobs(id),
  raw_text TEXT NOT NULL,
  title TEXT NULL,
  authors_text TEXT NULL,
  doi TEXT NULL,
  publication_year INTEGER NULL,
  venue TEXT NULL,
  status TEXT NOT NULL CHECK (
    status IN ('found', 'not_found', 'uncertain', 'conflict', 'lookup_failed')
  ),
  existence_status TEXT NOT NULL CHECK (
    existence_status IN ('exists', 'missing', 'uncertain', 'conflicting', 'lookup_failed')
  ),
  confidence NUMERIC(4,3) NOT NULL,
  indexed_sources_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  similarity_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  input_reference_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  review_status TEXT NOT NULL CHECK (
    review_status IN ('pending_human_review', 'approved', 'rejected', 'revision_required')
  ) DEFAULT 'pending_human_review',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS crawler_items_job_id_idx
ON crawler_items (job_id);

CREATE INDEX IF NOT EXISTS crawler_items_review_status_idx
ON crawler_items (review_status);

CREATE TABLE IF NOT EXISTS crawler_source_results (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL REFERENCES crawler_items(id),
  source TEXT NOT NULL,
  status TEXT NOT NULL CHECK (
    status IN ('found', 'not_found', 'not_configured', 'lookup_failed')
  ),
  request_url TEXT NULL,
  status_code INTEGER NULL,
  exists_in_source BOOLEAN NOT NULL DEFAULT FALSE,
  metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  similarity_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  error_message TEXT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS crawler_source_results_item_id_idx
ON crawler_source_results (item_id);

CREATE INDEX IF NOT EXISTS crawler_source_results_source_idx
ON crawler_source_results (source);

CREATE TABLE IF NOT EXISTS crawler_artifacts (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL REFERENCES crawler_items(id),
  source TEXT NOT NULL,
  url TEXT NOT NULL,
  file_path TEXT NULL,
  content_type TEXT NULL,
  download_status TEXT NOT NULL CHECK (
    download_status IN ('downloaded', 'skipped', 'failed')
  ),
  download_error TEXT NULL,
  markdown_path TEXT NULL,
  markdown_status TEXT NOT NULL CHECK (
    markdown_status IN ('converted', 'pending', 'failed')
  ) DEFAULT 'pending',
  markdown_error TEXT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS crawler_artifacts_item_id_idx
ON crawler_artifacts (item_id);

CREATE INDEX IF NOT EXISTS crawler_artifacts_download_status_idx
ON crawler_artifacts (download_status);
