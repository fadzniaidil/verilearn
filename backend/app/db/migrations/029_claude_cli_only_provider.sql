-- Drop the HTTP AI providers; the local Claude Code CLI is now the only one.
--
-- The CLI authenticates through its own signed-in session, so the application
-- no longer stores an AI credential at all. `encrypted_api_key` is removed
-- rather than left dormant: an unused column holding secrets is a liability,
-- and nothing reads it any more.
--
-- Verified before writing this migration: no row in either the Docker or the
-- local database had a key stored, so this drops no data.

UPDATE ai_provider_settings
SET provider = 'claude_cli',
    model = 'claude-sonnet-5',
    -- Prior rows were configured for a provider that no longer exists, and
    -- their credential is gone. Re-enabling is an explicit admin action.
    enabled = FALSE,
    updated_at = NOW()
WHERE provider <> 'claude_cli';

ALTER TABLE ai_provider_settings
  DROP CONSTRAINT IF EXISTS ai_provider_settings_provider_check;

ALTER TABLE ai_provider_settings
  ADD CONSTRAINT ai_provider_settings_provider_check
  CHECK (provider = 'claude_cli');

ALTER TABLE ai_provider_settings
  DROP COLUMN IF EXISTS encrypted_api_key;
