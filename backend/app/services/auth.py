import base64
import hashlib
import hmac

from psycopg import Connection

from app.schemas.auth import AuthLoginRequest, AuthSession, AuthUser

ROLE_PROFILES = {
    "student": {
        "landing_page": "student",
        "permissions": [
            "dashboard:view",
            "submission:create",
            "submission:upload",
            "analysis:run",
            "feedback:view",
        ],
    },
    "supervisor": {
        "landing_page": "supervisor",
        "permissions": [
            "dashboard:view",
            "review_queue:view",
            "review_queue:decide",
            "supervisor_dashboard:view",
            "student_feedback:create",
        ],
    },
    "admin": {
        "landing_page": "admin",
        "permissions": [
            "dashboard:view",
            "users:manage",
            "roles:manage",
            "student_supervisor:assign",
            "settings:manage",
            "audit:view",
            "review_queue:view",
            "supervisor_dashboard:view",
        ],
    },
    "examiner": {
        "landing_page": "examiner",
        "permissions": [
            "dashboard:view",
            "review_queue:view",
            "analysis:view",
            "rubric:view",
        ],
    },
    "programme_coordinator": {
        "landing_page": "coordinator",
        "permissions": [
            "dashboard:view",
            "supervisor_dashboard:view",
            "audit:view",
            "reports:view",
        ],
    },
}


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash.startswith("pbkdf2_sha256$"):
        return False

    try:
        _, iterations_text, salt_text, digest_text = password_hash.split("$", 3)
        iterations = int(iterations_text)
        salt = base64.b64decode(salt_text.encode("ascii"))
        expected_digest = base64.b64decode(digest_text.encode("ascii"))
    except (ValueError, TypeError):
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def login(connection: Connection, payload: AuthLoginRequest) -> AuthSession:
    row = connection.execute(
        """
        SELECT id, username, name, email, role, password_hash
        FROM users
        WHERE username = %s
        """,
        (payload.username,),
    ).fetchone()
    if row is None or not verify_password(payload.password, row["password_hash"]):
        raise KeyError(payload.username)

    role_profile = ROLE_PROFILES[row["role"]]

    return AuthSession(
        user=AuthUser(
            id=row["id"],
            username=row["username"],
            name=row["name"],
            email=row["email"],
            role=row["role"],
        ),
        permissions=list(role_profile["permissions"]),
        landing_page=str(role_profile["landing_page"]),
    )
