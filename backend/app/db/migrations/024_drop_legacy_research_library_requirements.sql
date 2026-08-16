-- Finalize migration from the early one-source-per-paper schema. Provenance now
-- lives in research_library_sources, so legacy columns must not block inserts.
-- Databases created from the current 020 schema never had these columns, so each
-- relaxation is applied only when the column is actually present.
DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'research_library_papers'
      AND column_name = 'crawler_paper_id'
  ) THEN
    ALTER TABLE research_library_papers ALTER COLUMN crawler_paper_id DROP NOT NULL;
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'research_library_papers'
      AND column_name = 'source_db'
  ) THEN
    ALTER TABLE research_library_papers ALTER COLUMN source_db DROP NOT NULL;
  END IF;
END
$$;
