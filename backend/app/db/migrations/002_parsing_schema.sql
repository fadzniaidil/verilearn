CREATE TABLE IF NOT EXISTS parsed_documents (
  id TEXT PRIMARY KEY,
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  parser_name TEXT NOT NULL,
  parser_version TEXT NOT NULL,
  source_format TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('parsed', 'needs_review', 'failed')),
  extracted_text TEXT NOT NULL DEFAULT '',
  paragraph_count INTEGER NOT NULL DEFAULT 0,
  citation_count INTEGER NOT NULL DEFAULT 0,
  reference_count INTEGER NOT NULL DEFAULT 0,
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS parsed_documents_thesis_version_id_idx
  ON parsed_documents (thesis_version_id);
CREATE INDEX IF NOT EXISTS parsed_documents_status_idx
  ON parsed_documents (status);
CREATE INDEX IF NOT EXISTS parsed_documents_created_at_idx
  ON parsed_documents (created_at);

CREATE TABLE IF NOT EXISTS citations (
  id TEXT PRIMARY KEY,
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  raw_text TEXT NOT NULL,
  normalized_text TEXT NOT NULL,
  context_text TEXT NOT NULL,
  paragraph_index INTEGER NOT NULL,
  character_start INTEGER NULL,
  character_end INTEGER NULL,
  extraction_confidence NUMERIC(4,3) NOT NULL,
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS citations_parsed_document_id_idx
  ON citations (parsed_document_id);
CREATE INDEX IF NOT EXISTS citations_thesis_version_id_idx
  ON citations (thesis_version_id);
CREATE INDEX IF NOT EXISTS citations_normalized_text_idx
  ON citations (normalized_text);

CREATE TABLE IF NOT EXISTS document_references (
  id TEXT PRIMARY KEY,
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  raw_text TEXT NOT NULL,
  title TEXT NULL,
  authors_text TEXT NULL,
  publication_year INTEGER NULL,
  doi TEXT NULL,
  bibliography_index INTEGER NOT NULL,
  extraction_confidence NUMERIC(4,3) NOT NULL,
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS references_parsed_document_id_idx
  ON document_references (parsed_document_id);
CREATE INDEX IF NOT EXISTS references_thesis_version_id_idx
  ON document_references (thesis_version_id);
CREATE INDEX IF NOT EXISTS references_doi_idx
  ON document_references (doi);
CREATE INDEX IF NOT EXISTS references_publication_year_idx
  ON document_references (publication_year);
