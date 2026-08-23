from fastapi import Cookie, Depends, HTTPException
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.services.auth import verify_session_token


def get_current_user(
    session_token: str | None = Cookie(default=None, alias="verilearn_session"),
    connection: Connection = Depends(get_connection),
) -> AuthUser:
    if not session_token:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        payload = verify_session_token(session_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired session") from exc
    row = connection.execute(
        "SELECT id, username, name, email, role FROM users WHERE id = %s AND role = %s",
        (payload["user_id"], payload["role"]),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return AuthUser(**row)
