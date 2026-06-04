from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.auth import AuthLoginRequest, AuthSession
from app.services.auth import login

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthSession)
async def post_login(
    payload: AuthLoginRequest,
    connection: Connection = Depends(get_connection),
) -> AuthSession:
    try:
        return login(connection, payload)
    except KeyError as exc:
        raise HTTPException(status_code=401, detail="Invalid username or password") from exc
