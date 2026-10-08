"""Supervisor corrections to a rubric pre-score.

The rubric engine produces a pre-score: it prioritises and explains review work
and is never the final academic mark. A supervisor who could see the score was
wrong previously had no way to say so on the record.

Two rules shape this module, and both come from the project's own constraints:

1. **The engine's score is never altered.** "Never delete or overwrite prior
   analysis records" is a cross-cutting rule, and a score is an analysis record.
   Keeping both also preserves the measurement: the gap between what the engine
   scored and what the expert scored is the only signal that makes rubric weights
   improvable, and overwriting the original would destroy it.

2. **An override does not re-run routing.** Re-deriving a risk band from a
   correction would let an override quietly auto-approve a draft. Auto-approval
   must never widen through a side door, so a correction changes the record shown
   to humans and nothing else.
"""

import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.scoring import RubricScoreOverrideCreate, RubricScoreOverrideDetail


def _new_id() -> str:
    return str(uuid4())


def create_rubric_override(
    connection: Connection,
    *,
    rubric_score_id: str,
    payload: RubricScoreOverrideCreate,
    supervisor_id: str | None = None,
    expert_decision_id: str | None = None,
) -> RubricScoreOverrideDetail:
    """Record a correction beside the engine's score.

    Raises KeyError when the rubric score does not exist.
    """
    exists = connection.execute(
        "SELECT 1 FROM rubric_scores WHERE id = %s", (rubric_score_id,)
    ).fetchone()
    if exists is None:
        raise KeyError(rubric_score_id)

    override_id = _new_id()
    with connection.transaction():
        connection.execute(
            """
            INSERT INTO rubric_score_overrides (
              id, rubric_score_id, expert_decision_id, supervisor_id,
              existence_score, credibility_score, relevance_score, accuracy_score,
              total_score, reason
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                override_id,
                rubric_score_id,
                expert_decision_id,
                supervisor_id,
                payload.existence_score,
                payload.credibility_score,
                payload.relevance_score,
                payload.accuracy_score,
                payload.total_score,
                payload.reason,
            ),
        )
        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            )
            VALUES (%s, %s, 'rubric_score', %s, 'rubric_score_overridden', %s::jsonb)
            """,
            (
                _new_id(),
                supervisor_id,
                rubric_score_id,
                json.dumps(
                    {
                        "override_id": override_id,
                        "total_score": payload.total_score,
                        "expert_decision_id": expert_decision_id,
                    }
                ),
            ),
        )
    return get_rubric_override(connection, override_id)


def get_rubric_override(connection: Connection, override_id: str) -> RubricScoreOverrideDetail:
    row = connection.execute(
        """
        SELECT id, rubric_score_id, expert_decision_id, supervisor_id,
               existence_score, credibility_score, relevance_score, accuracy_score,
               total_score, reason, created_at
        FROM rubric_score_overrides
        WHERE id = %s
        """,
        (override_id,),
    ).fetchone()
    if row is None:
        raise KeyError(override_id)
    return RubricScoreOverrideDetail(**row)


def list_rubric_overrides(connection: Connection, rubric_score_id: str) -> list[dict]:
    """Corrections for one score, newest first.

    A list rather than a single current value: a later correction does not erase
    an earlier one, so the sequence of expert judgements stays readable.
    """
    return connection.execute(
        """
        SELECT id, rubric_score_id, expert_decision_id, supervisor_id,
               existence_score, credibility_score, relevance_score, accuracy_score,
               total_score, reason, created_at
        FROM rubric_score_overrides
        WHERE rubric_score_id = %s
        ORDER BY created_at DESC, id DESC
        """,
        (rubric_score_id,),
    ).fetchall()
