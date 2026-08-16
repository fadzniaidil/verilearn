CREATE TABLE research_library_papers (
  id TEXT PRIMARY KEY,
  normalized_doi TEXT NULL,
  title TEXT NOT NULL,
  authors_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  journal_conference TEXT NULL,
  publication_year INTEGER NULL,
  oa_status TEXT NULL,
  license TEXT NULL,
  landing_page_url TEXT NULL,
  pdf_url TEXT NULL,
  file_path TEXT NULL,
  ingestion_status TEXT NOT NULL
    CHECK (ingestion_status IN ('ready', 'needs_review')),
  review_status TEXT NOT NULL DEFAULT 'unreviewed'
    CHECK (review_status IN ('unreviewed', 'approved', 'rejected')),
  ingested_by_user_id TEXT NOT NULL REFERENCES users(id),
  source_evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX research_library_papers_doi_unique_idx
ON research_library_papers (normalized_doi)
WHERE normalized_doi IS NOT NULL;

CREATE INDEX research_library_papers_review_status_idx
ON research_library_papers (review_status, created_at DESC);

CREATE TABLE research_library_sources (
  id TEXT PRIMARY KEY,
  research_library_paper_id TEXT NOT NULL REFERENCES research_library_papers(id) ON DELETE RESTRICT,
  crawler_paper_id TEXT NOT NULL UNIQUE REFERENCES reference_crawler_papers(id) ON DELETE RESTRICT,
  source_db TEXT NOT NULL,
  evidence_snapshot_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  linked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX research_library_sources_paper_idx
ON research_library_sources (research_library_paper_id);

CREATE TABLE research_library_reference_links (
  id TEXT PRIMARY KEY,
  research_library_paper_id TEXT NOT NULL REFERENCES research_library_papers(id),
  reference_id TEXT NOT NULL REFERENCES document_references(id),
  match_method TEXT NOT NULL CHECK (match_method = 'exact_doi'),
  match_confidence DOUBLE PRECISION NOT NULL CHECK (match_confidence BETWEEN 0 AND 1),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (research_library_paper_id, reference_id)
);

CREATE INDEX research_library_reference_links_reference_idx
ON research_library_reference_links (reference_id);
