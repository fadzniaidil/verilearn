import base64
import hashlib
import secrets
import hmac
import json
import time

from psycopg import Connection

from app.schemas.auth import AuthLoginRequest, AuthSession, AuthUser
from app.core.config import settings

ROLE_PROFILES = {
    "student": {
        "landing_page": "student",
        "permissions": [
            "dashboard:view",
            "submission:create",
            "submission:upload",
            "analysis:run",
            "feedback:view",
            "evidence_graph:view",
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
            "evidence_graph:view",
            "research_library:view",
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
            "research_library:ingest",
            "research_library:view",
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
            "evidence_graph:view",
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


def create_session_token(user: AuthUser, now: int | None = None) -> str:
    issued_at = int(time.time()) if now is None else now
    payload = json.dumps(
        {"user_id": user.id, "role": user.role, "issued_at": issued_at},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    encoded = base64.urlsafe_b64encode(payload).rstrip(b"=")
    signature = hmac.new(settings.session_secret.encode("utf-8"), encoded, hashlib.sha256).digest()
    return f"{encoded.decode('ascii')}.{base64.urlsafe_b64encode(signature).rstrip(b'=').decode('ascii')}"


def verify_session_token(token: str, now: int | None = None) -> dict:
    try:
        encoded_text, signature_text = token.split(".", 1)
        encoded = encoded_text.encode("ascii")
        provided = base64.urlsafe_b64decode(signature_text + "=" * (-len(signature_text) % 4))
        expected = hmac.new(settings.session_secret.encode("utf-8"), encoded, hashlib.sha256).digest()
        if not hmac.compare_digest(provided, expected):
            raise ValueError("invalid signature")
        payload = json.loads(
            base64.urlsafe_b64decode(encoded_text + "=" * (-len(encoded_text) % 4)).decode("utf-8")
        )
        current_time = int(time.time()) if now is None else now
        issued_at = int(payload["issued_at"])
        if issued_at > current_time + 60 or current_time - issued_at > settings.session_max_age_seconds:
            raise ValueError("expired token")
        if payload["role"] not in ROLE_PROFILES:
            raise ValueError("invalid role")
        return payload
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("invalid session token") from exc


DEFAULT_PBKDF2_ITERATIONS = 260_000


def hash_password(password: str, *, iterations: int = DEFAULT_PBKDF2_ITERATIONS) -> str:
    """Encode a password in the same pbkdf2_sha256 format verify_password reads.

    The seeded demo accounts carry hashes generated offline in migration 008, so
    until now nothing in the application produced one. Tests need to create users
    they can actually sign in as, and inventing a second hash format for that
    would let the test path drift from the real one.
    """
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "$".join(
        [
            "pbkdf2_sha256",
            str(iterations),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(digest).decode("ascii"),
        ]
    )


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
