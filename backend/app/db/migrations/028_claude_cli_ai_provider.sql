-- Allow the local Claude Code CLI as an AI provider.
--
-- Unlike the HTTP providers it carries no API key: it runs as a subprocess and
-- uses the CLI's own logged-in session. Suitable for local development and
-- demos; see ARCHITECTURE.md for why it is not a production path.

ALTER TABLE ai_provider_settings
    DROP CONSTRAINT IF EXISTS ai_provider_settings_provider_check;

ALTER TABLE ai_provider_settings
    ADD CONSTRAINT ai_provider_settings_provider_check
    CHECK (provider IN ('openai', 'anthropic', 'ollama', 'claude_cli'));
