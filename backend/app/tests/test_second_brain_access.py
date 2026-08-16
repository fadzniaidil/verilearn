import pytest

from app.schemas.auth import AuthUser
from app.services.auth import create_session_token, verify_session_token
from app.services.second_brain.access import can_view_thesis_graph
from app.services.second_brain.research_library import normalize_doi


class _Result:
    def __init__(self, exists: bool):
        self.exists = exists

    def fetchone(self):
        return {"exists": 1} if self.exists else None


class _Connection:
    def __init__(self, exists: bool):
        self.exists = exists
        self.statement = ""
        self.parameters = ()

    def execute(self, statement, parameters):
        self.statement = statement
        self.parameters = parameters
        return _Result(self.exists)


def _user(role: str) -> AuthUser:
    return AuthUser(
        id=f"{role}-1",
        username=role,
        name=role.title(),
        email=f"{role}@example.com",
        role=role,
    )


def test_signed_session_token_round_trip_and_tamper_rejection() -> None:
    token = create_session_token(_user("student"), now=1_000)

    assert verify_session_token(token, now=1_001)["user_id"] == "student-1"
    with pytest.raises(ValueError):
        verify_session_token(f"{token}x", now=1_001)


def test_expired_session_token_is_rejected() -> None:
    token = create_session_token(_user("student"), now=1_000)

    with pytest.raises(ValueError):
        verify_session_token(token, now=1_000_000)


@pytest.mark.parametrize("role", ["student", "supervisor", "examiner"])
def test_graph_access_uses_role_specific_database_scope(role: str) -> None:
    connection = _Connection(exists=True)

    assert can_view_thesis_graph(connection, _user(role), "submission-1") is True
    assert connection.parameters[-1] in {"student-1", "supervisor-1", "submission-1"}


@pytest.mark.parametrize("role", ["admin", "programme_coordinator"])
def test_unscoped_roles_cannot_view_thesis_graph(role: str) -> None:
    assert can_view_thesis_graph(_Connection(exists=True), _user(role), "submission-1") is False


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://doi.org/10.1000/Example.", "10.1000/example"),
        ("DOI: 10.5555/ABC", "10.5555/abc"),
        (None, None),
    ],
)
def test_research_library_normalizes_doi_for_exact_linking(raw, expected) -> None:
    assert normalize_doi(raw) == expected
