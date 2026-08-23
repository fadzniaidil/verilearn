from fastapi import APIRouter, Depends, HTTPException, Response
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.auth import AuthLoginRequest, AuthSession
from app.core.config import settings
from app.services.auth import create_session_token, login

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthSession)
async def post_login(
    payload: AuthLoginRequest,
    response: Response,
    connection: Connection = Depends(get_connection),
) -> AuthSession:
    try:
        session = login(connection, payload)
        response.set_cookie(
            key="verilearn_session",
            value=create_session_token(session.user),
            max_age=settings.session_max_age_seconds,
            httponly=True,
            secure=settings.session_cookie_secure,
            samesite="lax",
            path="/api",
        )
        return session
    except KeyError as exc:
        raise HTTPException(status_code=401, detail="Invalid username or password") from exc
