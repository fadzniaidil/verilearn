ALTER TABLE thesis_versions
ADD COLUMN IF NOT EXISTS markdown_engine TEXT NULL;

ALTER TABLE thesis_versions
ADD COLUMN IF NOT EXISTS markdown_warnings JSONB NOT NULL DEFAULT '[]'::jsonb;

CREATE INDEX IF NOT EXISTS thesis_versions_markdown_engine_idx
ON thesis_versions (markdown_engine);
