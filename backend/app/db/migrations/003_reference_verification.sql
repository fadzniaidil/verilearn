CREATE TABLE IF NOT EXISTS crossref_lookup_cache (
  id TEXT PRIMARY KEY,
  lookup_key TEXT NOT NULL UNIQUE,
  lookup_type TEXT NOT NULL CHECK (lookup_type IN ('doi', 'bibliographic')),
  request_url TEXT NOT NULL,
  status_code INTEGER NULL,
  response_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  error_message TEXT NULL,
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS crossref_lookup_cache_lookup_type_idx
  ON crossref_lookup_cache (lookup_type);

CREATE TABLE IF NOT EXISTS reference_verifications (
  id TEXT PRIMARY KEY,
  reference_id TEXT NOT NULL REFERENCES document_references(id),
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  source TEXT NOT NULL CHECK (source IN ('crossref')),
  lookup_cache_id TEXT NULL REFERENCES crossref_lookup_cache(id),
  status TEXT NOT NULL CHECK (
    status IN (
      'verified',
      'not_found',
      'uncertain',
      'conflict',
      'lookup_failed'
    )
  ),
  matched_doi TEXT NULL,
  matched_title TEXT NULL,
  matched_authors_text TEXT NULL,
  matched_publication_year INTEGER NULL,
  matched_venue TEXT NULL,
  confidence NUMERIC(4,3) NOT NULL,
  match_explanation TEXT NOT NULL,
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS reference_verifications_reference_id_idx
  ON reference_verifications (reference_id);
CREATE INDEX IF NOT EXISTS reference_verifications_parsed_document_id_idx
  ON reference_verifications (parsed_document_id);
CREATE INDEX IF NOT EXISTS reference_verifications_thesis_version_id_idx
  ON reference_verifications (thesis_version_id);
CREATE INDEX IF NOT EXISTS reference_verifications_status_idx
  ON reference_verifications (status);
CREATE INDEX IF NOT EXISTS reference_verifications_created_at_idx
  ON reference_verifications (created_at);
