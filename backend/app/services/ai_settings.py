"""Runtime configuration for the AI assessment step.

The application supports exactly one provider: the locally installed Claude Code
CLI. It authenticates through its own signed-in session, so no API credential is
stored, transmitted, or encrypted here — there is nothing to leak.

The trade is deployment reach. The `claude` binary must exist and be signed in
*in the process running the backend*, so AI verification works when the backend
runs on a developer machine with Claude Code installed, and not on a host
without it. This is also why the project has no container runtime: a
containerised backend cannot reach a signed-in CLI. See ARCHITECTURE.md.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from psycopg import Connection

from app.core.config import settings
from app.schemas.admin import (
    AIProviderSettingsDetail,
    AIProviderSettingsUpdate,
    AIProviderTestResult,
)

PROVIDER = "claude_cli"
# Both are local CLIs driven as subprocesses, authenticating through their own
# signed-in sessions. That shared shape is the reason a second one is acceptable
# here: the application still stores no credential. Migration 029's removal of
# the HTTP providers is not reopened by this.
PROVIDERS = ("claude_cli", "codex_cli")

PROVIDER_LABELS = {
    "claude_cli": "Local Claude Code CLI",
    "codex_cli": "Local Codex CLI",
}


def default_model_for(provider: str) -> str:
    return settings.codex_cli_model if provider == "codex_cli" else settings.claude_cli_model


@dataclass(frozen=True)
class RuntimeAIConfig:
    provider: str
    model: str
    enabled: bool

    @property
    def is_ready(self) -> bool:
        """Whether an assessment can be attempted.

        One definition, used at every call site. Enablement only: whether the
        binary is present, the session signed in, and the account allowed to use
        the chosen model are all things that fail at the request. Pretending to
        know them here would make an unavailable provider look ready.
        """
        return self.enabled


def get_ai_settings(connection: Connection) -> AIProviderSettingsDetail:
    row = connection.execute(
        "SELECT provider, model, models, enabled, updated_at FROM ai_provider_settings WHERE id = 'default'"
    ).fetchone()
    if row is None:
        return AIProviderSettingsDetail(
            provider=PROVIDER,
            model=settings.claude_cli_model,
            models={provider: default_model_for(provider) for provider in PROVIDERS},
            enabled=settings.ai_claim_analysis_enabled,
            updated_at=datetime.now(timezone.utc),
        )
    return AIProviderSettingsDetail(
        provider=row["provider"],
        model=row["model"],
        enabled=row["enabled"],
        # The model remembered for each provider, so switching away and back
        # does not hand one CLI the other's model name.
        models={
            provider: (row["models"] or {}).get(provider) or default_model_for(provider)
            for provider in PROVIDERS
        },
        updated_at=row["updated_at"],
    )


def update_ai_settings(
    connection: Connection, payload: AIProviderSettingsUpdate, actor_user_id: str
) -> AIProviderSettingsDetail:
    """Choose the active provider and the model it should use.

    The model is stored twice on purpose: `model` is the active provider's, read
    by everything downstream, and `models` remembers one per provider so
    switching back restores the right name rather than carrying the other CLI's
    model across - which would fail at the next verification run instead of here.
    """
    model = payload.model.strip()
    with connection.transaction():
        connection.execute(
            """
            INSERT INTO ai_provider_settings (id, provider, model, models, enabled, updated_by_user_id)
            VALUES ('default', %s, %s, %s::jsonb, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
              provider = EXCLUDED.provider,
              model = EXCLUDED.model,
              models = ai_provider_settings.models || EXCLUDED.models,
              enabled = EXCLUDED.enabled,
              updated_by_user_id = EXCLUDED.updated_by_user_id,
              updated_at = NOW()
            """,
            (
                payload.provider,
                model,
                json.dumps({payload.provider: model}),
                payload.enabled,
                actor_user_id,
            ),
        )
        connection.execute(
            """
            INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
            VALUES (%s, %s, 'ai_provider_settings', 'default', 'updated_ai_settings', %s::jsonb)
            """,
            (
                str(uuid4()),
                actor_user_id,
                json.dumps(
                    {
                        "provider": payload.provider,
                        "model": model,
                        "enabled": payload.enabled,
                    }
                ),
            ),
        )
    return get_ai_settings(connection)


def load_runtime_ai_config(connection: Connection) -> RuntimeAIConfig:
    row = connection.execute(
        "SELECT provider, model, enabled FROM ai_provider_settings WHERE id = 'default'"
    ).fetchone()
    provider = (row["provider"] if row else PROVIDER) or PROVIDER
    return RuntimeAIConfig(
        provider=provider,
        model=(row["model"] if row else None) or default_model_for(provider),
        enabled=bool((row and row["enabled"]) or settings.ai_claim_analysis_enabled),
    )


def run_provider_prompt(
    system_prompt: str,
    payload: dict,
    *,
    provider: str,
    model: str,
    connection: Connection | None = None,
    kind: str = "assessment",
    prompt_version: str = "",
    validate: Callable[[str], object] | None = None,
) -> str:
    """Send a prompt to whichever CLI is selected, reusing a stored answer if there is one.

    The single place the provider choice turns into a subprocess, and therefore
    the single place worth caching: every assessment in the product - reference
    plausibility, claim evidence, council deliberation - passes through here, so
    one cache serves all of them and none can forget to use it.

    `connection` is optional because a caller without one can still ask the
    model; it only loses the saving. Caching is an optimisation and must never
    become a precondition for checking a draft.

    Both CLI failures are re-raised as `AIProviderError` so a caller can degrade
    on one exception without importing either CLI's module - and, more
    importantly, so no caller can catch one and silently miss the other, which
    would turn an unavailable provider into an assessment that never happened.
    A failure is deliberately never cached: "this could not be checked" must be
    retried, not remembered and served as an answer.

    `validate`, when given, parses the answer and raises if it is unusable. A
    malformed answer is then never cached (it would otherwise be served back
    for the same input forever), and a cached one that fails it is treated as
    a miss. The caller still sees the raised error and decides how to degrade.
    """
    from app.services.ai_cache import cache_key, get_cached_response, store_response
    from app.services.ai_cli import (
        ClaudeCLIError,
        CodexCLIError,
        run_codex_prompt,
        run_structured_prompt,
    )

    key = None
    if connection is not None:
        key = cache_key(
            kind=kind,
            system_prompt=system_prompt,
            payload=payload,
            provider=provider,
            model=model,
            prompt_version=prompt_version,
        )
        cached = get_cached_response(connection, key)
        if cached is not None:
            try:
                if validate is not None:
                    validate(cached)
                return cached
            except Exception:  # noqa: BLE001 - a bad cached answer is a miss, not a result
                pass

    try:
        if provider == "codex_cli":
            output = run_codex_prompt(system_prompt, payload, model)
        else:
            output = run_structured_prompt(system_prompt, payload, model)
    except (ClaudeCLIError, CodexCLIError) as exc:
        raise AIProviderError(str(exc)) from exc

    if validate is not None:
        validate(output)
    if connection is not None and key is not None:
        store_response(
            connection,
            key=key,
            kind=kind,
            provider=provider,
            model=model,
            prompt_version=prompt_version,
            response_text=output,
        )
    return output


class AIProviderError(RuntimeError):
    """Neither CLI could produce an assessment. Carries the reason, not the CLI's internals."""


def test_ai_connection(connection: Connection) -> AIProviderTestResult:
    """Prove the selected CLI is installed, signed in, and answering on this host."""
    config = load_runtime_ai_config(connection)
    label = PROVIDER_LABELS.get(config.provider, config.provider)

    try:
        run_provider_prompt(
            'Reply with exactly {"ok": true} and nothing else.',
            {"ping": True},
            provider=config.provider,
            model=config.model,
        )
    except AIProviderError as exc:
        return AIProviderTestResult(
            success=False, provider=config.provider, model=config.model, message=str(exc)
        )
    return AIProviderTestResult(
        success=True,
        provider=config.provider,
        model=config.model,
        message=(
            f"{label} responded. It runs on the machine hosting the backend and uses that "
            "machine's own signed-in session, so this result only vouches for this host."
        ),
    )
