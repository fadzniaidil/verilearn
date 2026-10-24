-- Supervisor-approved papers waiting to enter the Second Brain vault.
--
-- VERILEARN never writes into the vault: ingestion, conversion and validation
-- belong to the vault's own `vault_manager.py`. What VERILEARN can do is the
-- part only it knows - which reference a supervisor vouched for, from which
-- source, under which licence - and leave a PDF plus a manifest in a staging
-- directory for the vault tooling to import.
--
-- One row per approved paper, keyed by DOI, so two students citing the same
-- article stage it once. The row records who approved it and from which
-- reference; the files on disk are the hand-off, this row is the audit.
CREATE TABLE IF NOT EXISTS second_brain_staging (
  id TEXT PRIMARY KEY,
  doi TEXT NOT NULL,
  title TEXT NOT NULL,
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  reference_id TEXT NOT NULL REFERENCES document_references(id),
  source_db TEXT NULL,
  source_url TEXT NOT NULL,
  license TEXT NULL,
  oa_status TEXT NULL,
  pdf_path TEXT NOT NULL,
  manifest_path TEXT NOT NULL,
  file_size_bytes BIGINT NOT NULL,
  sha256 TEXT NOT NULL,
  -- 'staged' until the vault tooling reports back. The later states belong to
  -- the vault import step, never to VERILEARN's own request path.
  status TEXT NOT NULL DEFAULT 'staged' CHECK (status IN ('staged', 'imported', 'rejected')),
  approved_by_user_id TEXT NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS second_brain_staging_doi_idx
  ON second_brain_staging (lower(doi));
