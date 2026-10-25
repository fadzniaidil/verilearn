-- AI-guided paper search for the Second Brain (docs/ai-crawler-plan.md).
--
-- A supervisor or admin gives a topic; the AI plans queries, the scholarly
-- APIs are searched, and the AI ranks each result with a reason. The output is
-- a shortlist for a human, never a decision: phase 1 downloads nothing, and
-- `decision` stays 'pending' until a person acts on a candidate.
CREATE TABLE IF NOT EXISTS paper_crawl_jobs (
  id TEXT PRIMARY KEY,
  topic TEXT NOT NULL CHECK (length(btrim(topic)) BETWEEN 3 AND 500),
  params_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_by_user_id TEXT NOT NULL REFERENCES users(id),
  status TEXT NOT NULL DEFAULT 'queued'
    CHECK (status IN ('queued', 'searching', 'screening', 'ready', 'failed')),
  query_plan_json JSONB NULL,
  -- How the shortlist was ranked: 'ai', or why it was not ('ai_disabled',
  -- 'ai_failed'). An unranked shortlist is still usable, just not sorted.
  screening_status TEXT NULL,
  ai_provider TEXT NULL,
  ai_model TEXT NULL,
  candidate_count INTEGER NOT NULL DEFAULT 0,
  error TEXT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  started_at TIMESTAMPTZ NULL,
  finished_at TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS paper_crawl_jobs_created_idx ON paper_crawl_jobs (created_at DESC);

-- One running job per person: each job fans out to several rate-limited APIs.
CREATE UNIQUE INDEX IF NOT EXISTS paper_crawl_jobs_one_active_per_user_idx
  ON paper_crawl_jobs (created_by_user_id) WHERE status IN ('queued', 'searching', 'screening');

CREATE TABLE IF NOT EXISTS paper_crawl_candidates (
  id TEXT PRIMARY KEY,
  job_id TEXT NOT NULL REFERENCES paper_crawl_jobs(id) ON DELETE CASCADE,
  -- DOI when known, otherwise a normalised title; unique per job.
  dedupe_key TEXT NOT NULL,
  doi TEXT NULL,
  title TEXT NOT NULL,
  authors_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  year INTEGER NULL,
  venue TEXT NULL,
  abstract TEXT NULL,
  source_db TEXT NULL,
  landing_page_url TEXT NULL,
  oa_pdf_url TEXT NULL,
  license TEXT NULL,
  oa_status TEXT NULL,
  copy_kind TEXT NULL,
  copy_label TEXT NULL,
  ai_relevance TEXT NULL CHECK (ai_relevance IN ('high', 'medium', 'low', 'off_topic')),
  ai_confidence NUMERIC(4, 3) NULL CHECK (ai_confidence BETWEEN 0 AND 1),
  ai_reason TEXT NULL,
  paper_type TEXT NULL CHECK (paper_type IN ('survey', 'empirical', 'method', 'position', 'other')),
  prompt_version TEXT NULL,
  decision TEXT NOT NULL DEFAULT 'pending'
    CHECK (decision IN ('pending', 'approved', 'rejected', 'staged', 'skipped_no_oa', 'failed')),
  decided_by_user_id TEXT NULL REFERENCES users(id),
  decided_at TIMESTAMPTZ NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (job_id, dedupe_key)
);

CREATE INDEX IF NOT EXISTS paper_crawl_candidates_job_idx ON paper_crawl_candidates (job_id);
