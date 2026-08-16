import json
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

import httpx
from psycopg import Connection

from app.core.config import settings
from app.schemas.admin import AIProviderSettingsDetail, AIProviderSettingsUpdate, AIProviderTestResult


@dataclass(frozen=True)
class RuntimeAIConfig:
    provider: str
    model: str
    api_key: str
    enabled: bool
    base_url: str = ""


def get_ai_settings(connection: Connection) -> AIProviderSettingsDetail:
    row = connection.execute(
        "SELECT provider, model, enabled, encrypted_api_key IS NOT NULL AS api_key_configured, updated_at FROM ai_provider_settings WHERE id = 'default'"
    ).fetchone()
    if row is None:
        return AIProviderSettingsDetail(
            provider="openai", model=settings.openai_claim_model,
            enabled=settings.ai_claim_analysis_enabled,
            api_key_configured=bool(settings.openai_api_key),
            encryption_configured=bool(settings.ai_settings_encryption_key),
            updated_at=datetime.now(timezone.utc),
        )
    return AIProviderSettingsDetail(
        provider=row["provider"], model=row["model"], enabled=row["enabled"],
        api_key_configured=bool(row["api_key_configured"] or _environment_key(row["provider"])),
        encryption_configured=bool(settings.ai_settings_encryption_key), updated_at=row["updated_at"],
    )


def update_ai_settings(
    connection: Connection, payload: AIProviderSettingsUpdate, actor_user_id: str
) -> AIProviderSettingsDetail:
    if payload.api_key and not settings.ai_settings_encryption_key:
        raise ValueError("AI_SETTINGS_ENCRYPTION_KEY must be configured before saving an API key")
    with connection.transaction():
        if payload.api_key:
            connection.execute(
                """
                INSERT INTO ai_provider_settings (id, provider, model, enabled, encrypted_api_key, updated_by_user_id)
                VALUES ('default', %s, %s, %s, pgp_sym_encrypt(%s, %s), %s)
                ON CONFLICT (id) DO UPDATE SET provider = EXCLUDED.provider, model = EXCLUDED.model,
                  enabled = EXCLUDED.enabled, encrypted_api_key = EXCLUDED.encrypted_api_key,
                  updated_by_user_id = EXCLUDED.updated_by_user_id, updated_at = NOW()
                """,
                (payload.provider, payload.model.strip(), payload.enabled, payload.api_key,
                 settings.ai_settings_encryption_key, actor_user_id),
            )
        else:
            connection.execute(
                """
                INSERT INTO ai_provider_settings (id, provider, model, enabled, updated_by_user_id)
                VALUES ('default', %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET provider = EXCLUDED.provider, model = EXCLUDED.model,
                  enabled = EXCLUDED.enabled,
                  encrypted_api_key = CASE
                    WHEN ai_provider_settings.provider = EXCLUDED.provider
                    THEN ai_provider_settings.encrypted_api_key
                    ELSE NULL
                  END,
                  updated_by_user_id = EXCLUDED.updated_by_user_id, updated_at = NOW()
                """,
                (payload.provider, payload.model.strip(), payload.enabled, actor_user_id),
            )
        connection.execute(
            """INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
               VALUES (%s, %s, 'ai_provider_settings', 'default', 'ai_provider_settings_updated', %s::jsonb)""",
            (str(uuid4()), actor_user_id, json.dumps({
                "provider": payload.provider, "model": payload.model.strip(),
                "enabled": payload.enabled, "api_key_replaced": payload.api_key is not None,
            })),
        )
    return get_ai_settings(connection)


def load_runtime_ai_config(connection: Connection) -> RuntimeAIConfig:
    row = connection.execute(
        """
        SELECT provider, model, enabled,
          CASE WHEN encrypted_api_key IS NOT NULL AND %s <> ''
            THEN pgp_sym_decrypt(encrypted_api_key, %s) ELSE NULL END AS api_key
        FROM ai_provider_settings WHERE id = 'default'
        """,
        (settings.ai_settings_encryption_key, settings.ai_settings_encryption_key),
    ).fetchone()
    env_enabled = settings.ai_claim_analysis_enabled
    provider = row["provider"] if row else "openai"
    key = (row["api_key"] if row else None) or _environment_key(provider)
    model = row["model"] if row else settings.openai_claim_model
    base_url = settings.ollama_base_url if provider == "ollama" else (
        settings.openai_base_url if provider == "openai" else "https://api.anthropic.com"
    )
    return RuntimeAIConfig(provider, model, key or "", bool((row and row["enabled"]) or env_enabled), base_url)


def test_ai_connection(connection: Connection) -> AIProviderTestResult:
    config = load_runtime_ai_config(connection)
    if not config.api_key:
        return AIProviderTestResult(success=False, provider=config.provider, model=config.model, message="No API key is configured")
    try:
        if config.provider == "ollama":
            tags = httpx.get(
                f"{config.base_url.rstrip('/')}/api/tags",
                headers={"Authorization": f"Bearer {config.api_key}"},
                timeout=settings.ollama_request_timeout_seconds,
            )
            tags.raise_for_status()
            available = {
                value
                for item in tags.json().get("models", [])
                for value in (item.get("name"), item.get("model"))
                if isinstance(value, str)
            }
            if config.model not in available:
                return AIProviderTestResult(
                    success=False, provider=config.provider, model=config.model,
                    message=f"Ollama Cloud is reachable, but model '{config.model}' is unavailable for this account.",
                )
            response = httpx.post(
                f"{config.base_url.rstrip('/')}/api/chat",
                headers={"Authorization": f"Bearer {config.api_key}", "content-type": "application/json"},
                json={
                    "model": config.model,
                    "messages": [{"role": "user", "content": "Reply with OK"}],
                    "stream": False,
                    "options": {"temperature": 0},
                },
                timeout=settings.ollama_request_timeout_seconds,
            )
        elif config.provider == "anthropic":
            response = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": config.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": config.model, "max_tokens": 8, "messages": [{"role": "user", "content": "Reply OK"}]},
                timeout=settings.openai_request_timeout_seconds,
            )
        else:
            response = httpx.post(
                f"{settings.openai_base_url.rstrip('/')}/responses",
                headers={"Authorization": f"Bearer {config.api_key}", "content-type": "application/json"},
                json={"model": config.model, "input": "Reply OK", "max_output_tokens": 16, "store": False},
                timeout=settings.openai_request_timeout_seconds,
            )
        response.raise_for_status()
        return AIProviderTestResult(success=True, provider=config.provider, model=config.model, message="Connection successful")
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        provider_code = None
        if exc.response.headers.get("content-type", "").startswith("application/json"):
            error = exc.response.json().get("error")
            if isinstance(error, dict):
                provider_code = error.get("code")
        if code == 401:
            message = f"Authentication failed: the saved {config.provider} API key was rejected"
        elif code == 403:
            message = f"Access denied: the saved {config.provider} key cannot use model '{config.model}'"
        elif code == 429:
            message = "Connection failed: insufficient API quota or billing is not active"
        else:
            message = f"Connection failed: provider returned HTTP {code}"
        if provider_code and code != 429:
            message += f" ({provider_code})"
        return AIProviderTestResult(success=False, provider=config.provider, model=config.model, message=message)
    except (httpx.HTTPError, ValueError):
        message = (
            f"Cannot reach Ollama Cloud at {config.base_url}. Check the endpoint and network connection."
            if config.provider == "ollama"
            else "Connection failed: provider unavailable or response invalid"
        )
        return AIProviderTestResult(success=False, provider=config.provider, model=config.model, message=message)


def _environment_key(provider: str) -> str:
    if provider == "ollama":
        return settings.ollama_api_key
    return settings.anthropic_api_key if provider == "anthropic" else settings.openai_api_key
