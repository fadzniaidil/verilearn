-- Deterministic claim and evidence analysis. Every run is immutable and tied
-- to one parsed thesis version; uncertain results remain human-review evidence.
CREATE TABLE claim_analysis_runs (
  id TEXT PRIMARY KEY,
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  analyzer_name TEXT NOT NULL,
  analyzer_version TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('completed', 'completed_with_uncertainty', 'failed')),
  claim_count INTEGER NOT NULL DEFAULT 0 CHECK (claim_count >= 0),
  supported_count INTEGER NOT NULL DEFAULT 0 CHECK (supported_count >= 0),
  review_required_count INTEGER NOT NULL DEFAULT 0 CHECK (review_required_count >= 0),
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX claim_analysis_runs_parsed_created_idx
ON claim_analysis_runs (parsed_document_id, created_at DESC);

CREATE TABLE claims (
  id TEXT PRIMARY KEY,
  claim_analysis_run_id TEXT NOT NULL REFERENCES claim_analysis_runs(id),
  parsed_document_id TEXT NOT NULL REFERENCES parsed_documents(id),
  thesis_version_id TEXT NOT NULL REFERENCES thesis_versions(id),
  claim_text TEXT NOT NULL,
  paragraph_index INTEGER NOT NULL CHECK (paragraph_index >= 0),
  sentence_index INTEGER NOT NULL CHECK (sentence_index >= 0),
  claim_type TEXT NOT NULL CHECK (claim_type IN ('factual', 'quantitative', 'causal', 'comparative')),
  extraction_confidence DOUBLE PRECISION NOT NULL CHECK (extraction_confidence BETWEEN 0 AND 1),
  logical_consistency_status TEXT NOT NULL CHECK (logical_consistency_status IN ('consistent', 'possible_conflict', 'not_assessed')),
  argument_strength DOUBLE PRECISION NOT NULL CHECK (argument_strength BETWEEN 0 AND 1),
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX claims_run_idx ON claims (claim_analysis_run_id, paragraph_index, sentence_index);
CREATE INDEX claims_parsed_document_idx ON claims (parsed_document_id);

CREATE TABLE claim_evidence_results (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id),
  citation_id TEXT REFERENCES citations(id),
  reference_id TEXT REFERENCES document_references(id),
  alignment_score DOUBLE PRECISION NOT NULL CHECK (alignment_score BETWEEN 0 AND 1),
  support_status TEXT NOT NULL CHECK (support_status IN ('supported', 'partially_supported', 'unsupported', 'unverified')),
  factuality_status TEXT NOT NULL CHECK (factuality_status IN ('corroborated', 'uncertain', 'conflicting', 'not_checked')),
  verification_status TEXT,
  verification_confidence DOUBLE PRECISION CHECK (verification_confidence IS NULL OR verification_confidence BETWEEN 0 AND 1),
  explanation TEXT NOT NULL,
  evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  uncertainty_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX claim_evidence_results_claim_idx ON claim_evidence_results (claim_id);
CREATE INDEX claim_evidence_results_reference_idx ON claim_evidence_results (reference_id);
