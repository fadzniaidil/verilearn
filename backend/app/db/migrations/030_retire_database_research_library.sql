-- Retire the PostgreSQL research library.
--
-- The Second Brain is now the Obsidian research vault, read in place from
-- SECOND_BRAIN_VAULT_DIR. Its own CLI owns ingestion, synthesis, and auditing,
-- so VERILEARN keeps no second copy of that catalogue and no ingestion state
-- that could drift from the vault.
--
-- Verified empty before writing this migration: all four tables held zero rows,
-- so this drops no data. Thesis submissions, references, verifications, claims,
-- scores, and decisions are untouched.

DROP TABLE IF EXISTS research_library_reference_links;
DROP TABLE IF EXISTS research_library_content_versions;
DROP TABLE IF EXISTS research_library_sources;
DROP TABLE IF EXISTS research_library_papers;
