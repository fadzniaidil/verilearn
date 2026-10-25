"""Remember what the model already said.

Every assessment shells out to a CLI that reloads its full context, so a
re-check costs real tokens and real minutes. From the caller's side nothing
about that call is random: the same text, provider, model and prompt version
should produce the same answer, and asking twice buys nothing.

The key is a hash of exactly those four things, which is what makes the cache
safe rather than merely cheap. Change the draft, switch provider, change the
model or revise the prompt and the key changes with it - so a stale answer can
never outlive the thing it was an answer about. A cache keyed only on the text
would keep returning yesterday's verdict for a prompt that has since been fixed,
quietly reintroducing the bug the fix removed.

What is *not* cached is as deliberate: a failure never is. An unavailable model
must be retried on the next run, because remembering "this could not be checked"
and serving it as an answer is exactly the confusion the product exists to
prevent.
"""

import hashlib
import json
import logging

from psycopg import Connection

logger = logging.getLogger("verilearn.ai_cache")


def cache_key(
    *,
    kind: str,
    system_prompt: str,
    payload: dict,
    provider: str,
    model: str,
    prompt_version: str,
) -> str:
    """A stable fingerprint of everything that could change the answer.

    The payload is serialised with sorted keys so two logically identical
    requests do not miss each other over dictionary ordering - without that the
    cache would appear to work and quietly never hit.
    """
    material = json.dumps(
        {
            "kind": kind,
            "system_prompt": system_prompt,
            "payload": payload,
            "provider": provider,
            "model": model,
            "prompt_version": prompt_version,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def get_cached_response(connection: Connection, key: str) -> str | None:
    """The stored response, or None.

    A cache failure is never fatal: if this raises, the caller should still be
    able to ask the model. Losing a saving is an inconvenience; losing the check
    is a correctness problem.
    """
    try:
        row = connection.execute(
            "SELECT response_text FROM ai_response_cache WHERE cache_key = %s",
            (key,),
        ).fetchone()
        if row is None:
            return None
        connection.execute(
            """
            UPDATE ai_response_cache
            SET hit_count = hit_count + 1, last_used_at = NOW()
            WHERE cache_key = %s
            """,
            (key,),
        )
        return row["response_text"]
    except Exception:  # noqa: BLE001 - see docstring
        logger.exception("AI cache read failed; falling through to a live call")
        return None


def store_response(
    connection: Connection,
    *,
    key: str,
    kind: str,
    provider: str,
    model: str,
    prompt_version: str,
    response_text: str,
) -> None:
    """Remember a successful response. Errors are swallowed for the same reason."""
    try:
        connection.execute(
            """
            INSERT INTO ai_response_cache (
              cache_key, kind, provider, model, prompt_version, response_text
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            -- A row can only be overwritten after it failed its caller's
            -- validation (see `run_provider_prompt`), so the fresh answer wins.
            ON CONFLICT (cache_key) DO UPDATE SET response_text = EXCLUDED.response_text
            """,
            (key, kind, provider, model, prompt_version, response_text),
        )
    except Exception:  # noqa: BLE001
        logger.exception("AI cache write failed; the assessment itself is unaffected")


def cache_statistics(connection: Connection) -> dict:
    """What the cache has saved, for the administration screen.

    `hits` counts calls that did not happen. Reported because the cost argument
    for caching should be visible rather than asserted.
    """
    row = connection.execute(
        """
        SELECT
          COUNT(*) AS entries,
          COALESCE(SUM(hit_count), 0) AS hits,
          MAX(last_used_at) AS last_used_at
        FROM ai_response_cache
        """
    ).fetchone()
    return {
        "entries": row["entries"],
        "hits": row["hits"],
        "last_used_at": row["last_used_at"],
    }


def invalidate(connection: Connection, *, kind: str | None = None) -> int:
    """Drop cached responses, optionally of one kind only.

    Exists because a cache with no way to clear it is a liability: a prompt can
    be fixed in a way the key does not capture, and an administrator needs to be
    able to force fresh assessments without editing the database by hand.
    """
    if kind is None:
        result = connection.execute("DELETE FROM ai_response_cache")
    else:
        result = connection.execute("DELETE FROM ai_response_cache WHERE kind = %s", (kind,))
    return result.rowcount or 0
