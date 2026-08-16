from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.review import (
    ExpertDecisionCreate,
    ExpertDecisionDetail,
    ReviewQueueDetail,
    ReviewQueueList,
)
from app.services.review import (
    ReviewAlreadyDecidedError,
    create_expert_decision,
    get_review_queue_detail,
    list_review_queue,
)

router = APIRouter(prefix="/review-queue", tags=["review-queue"])


@router.get("", response_model=ReviewQueueList)
async def get_review_queue(
    connection: Connection = Depends(get_connection),
) -> ReviewQueueList:
    return list_review_queue(connection)


@router.get("/{review_queue_item_id}", response_model=ReviewQueueDetail)
async def get_review_queue_item(
    review_queue_item_id: str,
    connection: Connection = Depends(get_connection),
) -> ReviewQueueDetail:
    try:
        return get_review_queue_detail(connection, review_queue_item_id)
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
    connection: Connection = Depends(get_connection),
) -> ExpertDecisionDetail:
    try:
        return create_expert_decision(connection, review_queue_item_id, payload)
    except ReviewAlreadyDecidedError as exc:
        raise HTTPException(
            status_code=409,
            detail="This review item already has a final expert decision",
        ) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Review queue item not found") from exc
