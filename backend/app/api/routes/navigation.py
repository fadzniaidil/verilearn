from fastapi import APIRouter, Depends, HTTPException, Query, status
from psycopg import Connection
from psycopg.errors import UniqueViolation

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.navigation import NavigationItemCreate, NavigationItemDetail, NavigationItemUpdate
from app.services.navigation import create_navigation_item, list_navigation_items, update_navigation_item

router = APIRouter(prefix="/navigation", tags=["navigation"])


def _require_admin(user: AuthUser) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Only an administrator can manage navigation.")


@router.get("/items", response_model=list[NavigationItemDetail])
async def get_navigation_items(
    role: str | None = None,
    include_inactive: bool = Query(default=False),
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> list[NavigationItemDetail]:
    # The sidebar is built from this, so any signed-in user may read it - but a
    # non-admin only ever sees their own role's items, and never the inactive
    # ones, which are the admin's working state.
    if current_user.role != "admin":
        return list_navigation_items(connection, role=current_user.role, include_inactive=False)
    return list_navigation_items(connection, role=role, include_inactive=include_inactive)


@router.post("/items", response_model=NavigationItemDetail, status_code=status.HTTP_201_CREATED)
async def post_navigation_item(
    payload: NavigationItemCreate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> NavigationItemDetail:
    _require_admin(current_user)
    try:
        return create_navigation_item(connection, payload)
    except UniqueViolation as exc:
        raise HTTPException(status_code=409, detail="Route already exists") from exc


@router.put("/items/{item_id}", response_model=NavigationItemDetail)
async def put_navigation_item(
    item_id: str,
    payload: NavigationItemUpdate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> NavigationItemDetail:
    _require_admin(current_user)
    try:
        return update_navigation_item(connection, item_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Navigation item not found") from exc
    except UniqueViolation as exc:
        raise HTTPException(status_code=409, detail="Route already exists") from exc
