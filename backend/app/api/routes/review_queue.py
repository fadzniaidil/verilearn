from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import Connection

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.scoring import RubricScoreOverrideCreate, RubricScoreOverrideDetail
from app.schemas.review import (
    ExpertDecisionCreate,
    ExpertDecisionDetail,
    ReviewCommentCreate,
    ReviewCommentDetail,
    ReviewCommentList,
    ReviewQueueDetail,
    ReviewQueueList,
)
from app.services.access import (
    DECISION_ROLES,
    can_decide_review_queue_item,
    can_review_queue_item,
    supervisor_role_for_submission,
)
from app.services.review import (
    ReviewAlreadyDecidedError,
    UnknownReferenceVerdictError,
    create_expert_decision,
    create_review_comment,
    create_rubric_override,
    get_review_queue_detail,
    list_review_comments,
    list_review_queue,
)

router = APIRouter(prefix="/review-queue", tags=["review-queue"])


@router.get("", response_model=ReviewQueueList)
async def get_review_queue(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ReviewQueueList:
    # A supervisor sees their own queue. An examiner's remit is the routed set,
    # so they see the queue unscoped. No other role sees it at all: the list
    # carries student names and thesis titles.
    if current_user.role == "supervisor":
        return list_review_queue(connection, supervisor_id=current_user.id)
    if current_user.role == "examiner":
        return list_review_queue(connection)
    raise HTTPException(status_code=403, detail="This role cannot view the review queue.")


@router.get("/{review_queue_item_id}", response_model=ReviewQueueDetail)
async def get_review_queue_item(
    review_queue_item_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ReviewQueueDetail:
    if not can_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(status_code=404, detail="Review queue item not found")
    try:
        return get_review_queue_detail(
            connection,
            review_queue_item_id,
            viewer_role=_viewer_role(connection, current_user, review_queue_item_id),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Review queue item not found") from exc


@router.post(
    "/{review_queue_item_id}/decision",
    response_model=ExpertDecisionDetail,
    status_code=status.HTTP_201_CREATED,
)
async def post_expert_decision(
    review_queue_item_id: str,
    payload: ExpertDecisionCreate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ExpertDecisionDetail:
    # An academic decision is the one action in this system that is final for a
    # student, so the role check is explicit and narrow. Admin, examiner, and
    # coordinator views must never become decision paths (AGENTS.md).
    if current_user.role not in DECISION_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Only a supervisor can record an academic decision.",
        )
    if not can_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(status_code=404, detail="Review queue item not found")
    # Reached only by someone who can already see the item, so 403 is safe here:
    # it tells a co-supervisor why, rather than pretending the item vanished.
    if not can_decide_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(
            status_code=403,
            detail=(
                "Only the main supervisor can record a decision on this submission. "
                "As co-supervisor you can leave a comment."
            ),
        )
    try:
        return create_expert_decision(
            connection,
            review_queue_item_id,
            payload,
            supervisor_id=current_user.id,
        )
    except UnknownReferenceVerdictError as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                "A reference verdict named a reference that is not part of this draft: "
                f"{', '.join(exc.reference_ids)}"
            ),
        ) from exc
    except ReviewAlreadyDecidedError as exc:
        raise HTTPException(
            status_code=409,
            detail="This review item already has a final expert decision",
        ) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Review queue item not found") from exc


@router.post(
    "/{review_queue_item_id}/rubric-override",
    response_model=RubricScoreOverrideDetail,
    status_code=status.HTTP_201_CREATED,
)
async def post_rubric_override(
    review_queue_item_id: str,
    payload: RubricScoreOverrideCreate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> RubricScoreOverrideDetail:
    """Correct a rubric pre-score.

    The engine's score is left exactly as produced; the correction is recorded
    beside it. Routing is deliberately not re-run - see services/review/overrides.py.
    """
    if current_user.role not in DECISION_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Only a supervisor can override a rubric score.",
        )
    if not can_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(status_code=404, detail="Review queue item not found")
    # An override feeds the record the decision is built on, so it follows the
    # decision, not the reading right.
    if not can_decide_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(
            status_code=403,
            detail="Only the main supervisor can override a rubric score on this submission.",
        )

    rubric_score = connection.execute(
        """
        SELECT ra.rubric_score_id
        FROM review_queue_items rqi
        JOIN risk_assessments ra ON ra.id = rqi.risk_assessment_id
        WHERE rqi.id = %s
        """,
        (review_queue_item_id,),
    ).fetchone()
    if rubric_score is None:
        raise HTTPException(status_code=404, detail="Review queue item not found")

    try:
        return create_rubric_override(
            connection,
            rubric_score_id=rubric_score["rubric_score_id"],
            payload=payload,
            supervisor_id=current_user.id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Rubric score not found") from exc


@router.get("/{review_queue_item_id}/comments", response_model=ReviewCommentList)
async def get_review_comments(
    review_queue_item_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ReviewCommentList:
    if not can_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(status_code=404, detail="Review queue item not found")
    return list_review_comments(connection, review_queue_item_id)


@router.post(
    "/{review_queue_item_id}/comments",
    response_model=ReviewCommentDetail,
    status_code=status.HTTP_201_CREATED,
)
async def post_review_comment(
    review_queue_item_id: str,
    payload: ReviewCommentCreate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ReviewCommentDetail:
    """Leave an advisory note on a queue item.

    Open to both the main supervisor and the co-supervisors of the student - it
    is how an adviser contributes under the main-decides model. Deliberately not
    open to examiners: their contribution is the routed review itself, and a
    comment thread between examiner and supervisor is a workflow nobody has
    designed yet.
    """
    if current_user.role not in DECISION_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Only a supervisor can comment on a review item.",
        )
    if not can_review_queue_item(connection, current_user, review_queue_item_id):
        raise HTTPException(status_code=404, detail="Review queue item not found")

    author_role = _viewer_role(connection, current_user, review_queue_item_id)
    if author_role is None:
        raise HTTPException(status_code=404, detail="Review queue item not found")

    try:
        return create_review_comment(
            connection,
            review_queue_item_id,
            payload,
            author_user_id=current_user.id,
            author_role=author_role,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Review queue item not found") from exc


def _viewer_role(
    connection: Connection,
    user: AuthUser,
    review_queue_item_id: str,
) -> str | None:
    """'main', 'co', or None for the caller on this item.

    Resolved from the item's submission rather than passed in by the client: it
    decides which controls the screen offers and, for a comment, is frozen onto
    the stored row.
    """
    row = connection.execute(
        "SELECT submission_id FROM review_queue_items WHERE id = %s",
        (review_queue_item_id,),
    ).fetchone()
    if row is None:
        return None
    return supervisor_role_for_submission(connection, user, row["submission_id"])
