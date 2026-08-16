ALTER TABLE ai_provider_settings
    DROP CONSTRAINT IF EXISTS ai_provider_settings_provider_check;

ALTER TABLE ai_provider_settings
    ADD CONSTRAINT ai_provider_settings_provider_check
    CHECK (provider IN ('openai', 'anthropic', 'ollama'));
