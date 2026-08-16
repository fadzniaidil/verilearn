CREATE TABLE IF NOT EXISTS research_library_content_versions (
  id TEXT PRIMARY KEY,
  research_library_paper_id TEXT NOT NULL REFERENCES research_library_papers(id) ON DELETE RESTRICT,
  version_number INTEGER NOT NULL CHECK (version_number > 0),
  source_sha256 TEXT NULL,
  source_size_bytes BIGINT NULL CHECK (source_size_bytes IS NULL OR source_size_bytes >= 0),
  source_copy_path TEXT NULL,
  markdown_path TEXT NULL,
  extraction_status TEXT NOT NULL
    CHECK (extraction_status IN ('completed', 'failed')),
  parser_engine TEXT NULL,
  parser_warnings JSONB NOT NULL DEFAULT '[]'::jsonb,
  extraction_error TEXT NULL,
  created_by_user_id TEXT NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (research_library_paper_id, version_number)
);

CREATE INDEX IF NOT EXISTS research_library_content_versions_paper_created_idx
ON research_library_content_versions (research_library_paper_id, created_at DESC);

