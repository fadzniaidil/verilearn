CREATE TABLE IF NOT EXISTS reference_crawl_recommendations (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL REFERENCES submissions(id) ON DELETE CASCADE,
  reference_id TEXT NOT NULL REFERENCES document_references(id) ON DELETE CASCADE,
  source_db TEXT NULL,
  candidate_title TEXT NULL,
  candidate_doi TEXT NULL,
  candidate_authors_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  candidate_year INTEGER NULL,
  candidate_url TEXT NULL,
  match_confidence DOUBLE PRECISION NULL,
  status TEXT NOT NULL CHECK (status IN ('candidate_found', 'no_candidate_found')),
  evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (reference_id)
);

CREATE INDEX IF NOT EXISTS reference_crawl_recommendations_submission_idx
  ON reference_crawl_recommendations (submission_id, created_at DESC);
