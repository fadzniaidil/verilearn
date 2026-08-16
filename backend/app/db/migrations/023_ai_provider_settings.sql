CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS ai_provider_settings (
  id TEXT PRIMARY KEY DEFAULT 'default' CHECK (id = 'default'),
  provider TEXT NOT NULL CHECK (provider IN ('openai', 'anthropic')),
  model TEXT NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT FALSE,
  encrypted_api_key BYTEA,
  updated_by_user_id TEXT REFERENCES users(id),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO ai_provider_settings (id, provider, model, enabled)
VALUES ('default', 'openai', 'gpt-5-mini', FALSE)
ON CONFLICT (id) DO NOTHING;
