"""Advisory comments on a review queue item.

Option A of the supervision model: the main supervisor decides, co-supervisors
advise. `expert_decisions.comments` is bound to a decision and only the main
supervisor records one, so without these rows an adviser's input has nowhere to
live except outside the system.

These comments carry no decision authority. They never change a submission's
status, never feed routing, and are not an override path - they are one human
telling another what they made of the evidence.
"""

import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.review import ReviewCommentCreate, ReviewCommentDetail, ReviewCommentList


def _new_id() -> str:
    return str(uuid4())


def list_review_comments(
    connection: Connection,
    review_queue_item_id: str,
) -> ReviewCommentList:
    rows = connection.execute(
        """
        SELECT
          c.id,
          c.review_queue_item_id,
          c.submission_id,
          c.author_user_id,
          author.name AS author_name,
          c.author_role,
          c.body,
          c.created_at
        FROM review_comments c
        JOIN users author ON author.id = c.author_user_id
        WHERE c.review_queue_item_id = %s
        ORDER BY c.created_at ASC
        """,
        (review_queue_item_id,),
    ).fetchall()
    return ReviewCommentList(
        review_queue_item_id=review_queue_item_id,
        comments=[ReviewCommentDetail(**row) for row in rows],
    )


def create_review_comment(
    connection: Connection,
    review_queue_item_id: str,
    payload: ReviewCommentCreate,
    *,
    author_user_id: str,
    author_role: str,
) -> ReviewCommentDetail:
    """Record one advisory note.

    `author_role` is the caller's relationship to the student right now, resolved
    by the route from `access.supervisor_role_for_submission`, and frozen onto the
    row. Assignments change; a note has to stay readable afterwards as either the
    deciding supervisor's own reasoning or an adviser's input.
    """
    item = connection.execute(
        "SELECT submission_id FROM review_queue_items WHERE id = %s",
        (review_queue_item_id,),
    ).fetchone()
    if item is None:
        raise KeyError(review_queue_item_id)

    comment_id = _new_id()
    with connection.transaction():
        connection.execute(
            """
            INSERT INTO review_comments (
              id, review_queue_item_id, submission_id, author_user_id, author_role, body
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                comment_id,
                review_queue_item_id,
                item["submission_id"],
                author_user_id,
                author_role,
                payload.body,
            ),
        )
        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            )
            VALUES (%s, %s, 'review_comment', %s, 'created', %s::jsonb)
            """,
            (
                _new_id(),
                author_user_id,
                comment_id,
                json.dumps(
                    {
                        "review_queue_item_id": review_queue_item_id,
                        "submission_id": item["submission_id"],
                        "author_role": author_role,
                    }
                ),
            ),
        )

    comments = list_review_comments(connection, review_queue_item_id).comments
    return next(comment for comment in comments if comment.id == comment_id)
