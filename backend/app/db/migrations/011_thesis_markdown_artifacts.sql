ALTER TABLE thesis_versions
ADD COLUMN IF NOT EXISTS markdown_path TEXT NULL;

ALTER TABLE thesis_versions
ADD COLUMN IF NOT EXISTS markdown_status TEXT NOT NULL DEFAULT 'pending'
CHECK (markdown_status IN ('pending', 'converted', 'failed'));

ALTER TABLE thesis_versions
ADD COLUMN IF NOT EXISTS markdown_error TEXT NULL;

CREATE INDEX IF NOT EXISTS thesis_versions_markdown_status_idx
ON thesis_versions (markdown_status);
