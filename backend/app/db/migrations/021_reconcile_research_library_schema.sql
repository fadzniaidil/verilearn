-- Reconcile databases that applied an early version of migration 020 before the
-- research-library schema was finalized. Keep the migration additive and retain
-- every existing paper/source link.

ALTER TABLE research_library_papers
  ADD COLUMN IF NOT EXISTS ingestion_status TEXT;

UPDATE research_library_papers
SET ingestion_status = CASE
  WHEN normalized_doi IS NOT NULL AND (oa_status IS NOT NULL OR license IS NOT NULL OR file_path IS NOT NULL)
    THEN 'ready'
  ELSE 'needs_review'
END
WHERE ingestion_status IS NULL;

ALTER TABLE research_library_papers
  ALTER COLUMN ingestion_status SET NOT NULL;

ALTER TABLE research_library_papers
  DROP CONSTRAINT IF EXISTS research_library_papers_ingestion_status_check;
ALTER TABLE research_library_papers
  ADD CONSTRAINT research_library_papers_ingestion_status_check
  CHECK (ingestion_status IN ('ready', 'needs_review'));

ALTER TABLE research_library_papers
  DROP CONSTRAINT IF EXISTS research_library_papers_review_status_check;

UPDATE research_library_papers
SET review_status = CASE review_status
  WHEN 'metadata_ingested' THEN 'unreviewed'
  WHEN 'human_verified' THEN 'approved'
  ELSE review_status
END;

ALTER TABLE research_library_papers
  ALTER COLUMN review_status SET DEFAULT 'unreviewed';
ALTER TABLE research_library_papers
  ADD CONSTRAINT research_library_papers_review_status_check
  CHECK (review_status IN ('unreviewed', 'approved', 'rejected'));

CREATE TABLE IF NOT EXISTS research_library_sources (
  id TEXT PRIMARY KEY,
  research_library_paper_id TEXT NOT NULL REFERENCES research_library_papers(id) ON DELETE RESTRICT,
  crawler_paper_id TEXT NOT NULL UNIQUE REFERENCES reference_crawler_papers(id) ON DELETE RESTRICT,
  source_db TEXT NOT NULL,
  evidence_snapshot_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  linked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS research_library_sources_paper_idx
ON research_library_sources (research_library_paper_id);

DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'research_library_papers'
      AND column_name = 'crawler_paper_id'
  ) THEN
    EXECUTE $backfill$
      INSERT INTO research_library_sources (
        id, research_library_paper_id, crawler_paper_id, source_db, evidence_snapshot_json
      )
      SELECT
        'migrated-source:' || rlp.id,
        rlp.id,
        rlp.crawler_paper_id,
        rlp.source_db,
        rlp.source_evidence_json
      FROM research_library_papers rlp
      WHERE rlp.crawler_paper_id IS NOT NULL
      ON CONFLICT (crawler_paper_id) DO NOTHING
    $backfill$;
  END IF;
END
$$;
