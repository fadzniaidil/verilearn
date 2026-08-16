-- Finalize migration from the early one-source-per-paper schema. Provenance now
-- lives in research_library_sources, so legacy columns must not block inserts.
ALTER TABLE research_library_papers
  ALTER COLUMN crawler_paper_id DROP NOT NULL,
  ALTER COLUMN source_db DROP NOT NULL;
