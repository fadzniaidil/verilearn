ALTER TABLE reference_verifications
ADD COLUMN IF NOT EXISTS evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS reference_verifications_evidence_gin_idx
ON reference_verifications USING GIN (evidence_json);
