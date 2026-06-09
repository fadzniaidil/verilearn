CREATE TABLE IF NOT EXISTS reference_crawler_papers (
  id TEXT PRIMARY KEY,
  doi TEXT NULL,
  title TEXT NOT NULL,
  authors_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  journal_conference TEXT NULL,
  publication_year INTEGER NULL,
  pdf_url TEXT NULL,
  file_path TEXT NULL,
  file_size_bytes BIGINT NULL,
  source_db TEXT NOT NULL,
  quartile_index TEXT NULL,
  downloaded_at TIMESTAMPTZ NULL,
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS reference_crawler_papers_doi_unique_idx
  ON reference_crawler_papers (LOWER(doi))
  WHERE doi IS NOT NULL AND doi != '';

CREATE INDEX IF NOT EXISTS reference_crawler_papers_title_idx
  ON reference_crawler_papers (LOWER(title));

CREATE INDEX IF NOT EXISTS reference_crawler_papers_source_db_idx
  ON reference_crawler_papers (source_db);

CREATE INDEX IF NOT EXISTS reference_crawler_papers_publication_year_idx
  ON reference_crawler_papers (publication_year);
