-- A second local CLI provider: OpenAI's Codex, beside Claude Code.
--
-- Both are the same shape and that is why this is allowed at all: a local
-- binary, driven as a subprocess, authenticating through its own signed-in
-- session. The application still stores no API key. Migration 029 removed the
-- HTTP providers and that decision stands - this does not reopen it.

ALTER TABLE ai_provider_settings
  DROP CONSTRAINT IF EXISTS ai_provider_settings_provider_check;
ALTER TABLE ai_provider_settings
  ADD CONSTRAINT ai_provider_settings_provider_check
  CHECK (provider IN ('claude_cli', 'codex_cli'));

-- The model chosen for each provider, remembered separately.
--
-- Without this, switching provider and back would silently leave the old
-- provider's model name pointed at the new CLI - "claude-sonnet-5" handed to
-- Codex - which fails at the first verification run rather than at the moment
-- someone made the change.
--
-- `model` stays the *active* provider's model so every existing reader keeps
-- working unchanged; this column is the memory behind it.
ALTER TABLE ai_provider_settings
  ADD COLUMN IF NOT EXISTS models JSONB NOT NULL DEFAULT '{}'::jsonb;

UPDATE ai_provider_settings
SET models = jsonb_build_object(provider, model)
WHERE models = '{}'::jsonb;
