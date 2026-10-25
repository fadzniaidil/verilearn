"""Every data route requires a session, and the right one.

This is the regression guard for the review finding that one route of roughly
thirty-four validated the session. Authentication alone is not the fix: a
signed-in student must not be able to read another student's thesis analysis by
guessing an id, so each route is probed three ways - anonymous, wrong principal,
and right principal.

The anonymous probe list mirrors the table in docs/review/02-findings.md, so a
route that loses its guard fails here rather than in production.
"""

import os
from collections.abc import Iterator
from io import BytesIO
from uuid import uuid4

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.connection import get_connection
from app.main import create_app
from app.services.auth import hash_password

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")


@pytest.fixture()
def client(tmp_path) -> Iterator[TestClient]:
    original_database_url = settings.database_url
    original_upload_dir = settings.upload_dir
    settings.database_url = TEST_DATABASE_URL
    settings.upload_dir = tmp_path / "uploads"

    app = create_app()
    with TestClient(app) as test_client:
        for connection in get_connection():
            connection.execute(
                """
                TRUNCATE
                  claim_evidence_results, claims, claim_analysis_runs,
                  learning_policy_applications, audit_events,
                  student_supervisor_assignments, student_feedback,
                  expert_decisions, review_queue_items, risk_assessments,
                  rubric_scores, reference_verifications, reference_crawler_papers,
                  crossref_lookup_cache, citations, document_references,
                  parsed_documents, thesis_versions, submissions, users
                RESTART IDENTITY CASCADE
                """
            )
        yield test_client

    settings.database_url = original_database_url
    settings.upload_dir = original_upload_dir


def _create_user(role: str, email: str) -> tuple[str, str]:
    username = f"{role}-{uuid4().hex[:8]}"
    password = "Test@12345"
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (email) DO UPDATE
              SET username = EXCLUDED.username, password_hash = EXCLUDED.password_hash
            """,
            (str(uuid4()), username, f"{role.title()} User", email, role, hash_password(password)),
        )
    return username, password


def _login(client: TestClient, username: str, password: str = "Test@12345") -> dict:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["user"]


def _logout(client: TestClient) -> None:
    client.cookies.clear()


def _docx(paragraphs: list[str]) -> bytes:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.fixture()
def owned_submission(client: TestClient) -> dict:
    """A submission owned by one student and assigned to one supervisor."""
    owner_username, _ = _create_user("student", "owner@example.com")
    owner = _login(client, owner_username)
    created = client.post(
        "/api/submissions",
        json={
            "title": "Authorization Fixture",
            "student_name": "Owner Student",
            "student_email": "owner@example.com",
            "supervisor_name": "Owner Supervisor",
            "supervisor_email": "owner-supervisor@example.com",
        },
    ).json()
    client.post(
        f"/api/submissions/{created['id']}/versions",
        files={
            "file": (
                "draft.docx",
                _docx(["A claim (Smith, 2021).", "References", "Smith, J. (2021). A paper."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    client.post(f"/api/submissions/{created['id']}/analyze")
    return {"submission": created, "owner": owner, "owner_username": owner_username}


# ---------------------------------------------------------------------------
# Anonymous access
# ---------------------------------------------------------------------------

ANONYMOUS_PROBES = [
    ("GET", "/api/submissions/{submission_id}"),
    ("GET", "/api/submissions/{submission_id}/analysis"),
    ("GET", "/api/submissions/{submission_id}/claims"),
    ("GET", "/api/submissions/{submission_id}/knowledge-graph"),
    ("POST", "/api/submissions/{submission_id}/analyze"),
    ("POST", "/api/submissions/{submission_id}/verify"),
    ("POST", "/api/submissions/{submission_id}/verify-references"),
    ("POST", "/api/submissions/{submission_id}/analyze-claims"),
    ("POST", "/api/submissions/{submission_id}/score"),
    ("POST", "/api/submissions/{submission_id}/references/any-ref/second-brain"),
    ("GET", "/api/review-queue"),
    ("GET", "/api/second-brain/papers"),
    ("GET", "/api/second-brain/runs"),
    ("POST", "/api/second-brain/runs"),
    ("GET", "/api/second-brain/crawl-jobs"),
    ("POST", "/api/second-brain/crawl-jobs"),
    ("GET", "/api/second-brain/crawl-jobs/any-job"),
    ("POST", "/api/second-brain/crawl-jobs/any-job/decisions"),
    ("POST", "/api/second-brain/crawl-jobs/any-job/stage"),
    ("GET", "/api/students/{student_id}/feedback"),
    ("GET", "/api/students/{student_id}/submissions"),
    ("GET", "/api/students/{student_id}/supervisors"),
    ("GET", "/api/supervisors/{supervisor_id}/dashboard"),
    ("GET", "/api/supervisors/{supervisor_id}/submissions"),
    ("GET", "/api/navigation/items"),
    ("POST", "/api/v1/crawl/search"),
    ("GET", "/api/v1/crawl/doi?doi=10.1234/x"),
]


@pytest.mark.parametrize("method,path", ANONYMOUS_PROBES, ids=[f"{m} {p}" for m, p in ANONYMOUS_PROBES])
def test_anonymous_callers_are_rejected(client, owned_submission, method: str, path: str) -> None:
    submission = owned_submission["submission"]
    _logout(client)
    url = path.format(
        submission_id=submission["id"],
        student_id=submission["student_id"],
        supervisor_id=submission["supervisor_id"],
    )
    response = client.request(method, url, json={} if method == "POST" else None)
    assert response.status_code == 401, f"{method} {url} returned {response.status_code}"


def test_anonymous_caller_cannot_create_a_submission(client: TestClient) -> None:
    _logout(client)
    response = client.post(
        "/api/submissions",
        json={"title": "Anonymous", "student_name": "X", "student_email": "x@example.com"},
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Wrong principal
# ---------------------------------------------------------------------------


def test_another_student_cannot_read_a_submission(client, owned_submission) -> None:
    """The finding that mattered most: a signed-in student reading someone else's thesis."""
    submission = owned_submission["submission"]
    intruder_username, _ = _create_user("student", "intruder@example.com")
    _login(client, intruder_username)

    for path in (
        f"/api/submissions/{submission['id']}",
        f"/api/submissions/{submission['id']}/analysis",
        f"/api/submissions/{submission['id']}/knowledge-graph",
    ):
        assert client.get(path).status_code == 404, path
    assert client.post(f"/api/submissions/{submission['id']}/score").status_code == 404


def test_another_student_cannot_read_feedback_or_submissions(client, owned_submission) -> None:
    submission = owned_submission["submission"]
    intruder_username, _ = _create_user("student", "intruder2@example.com")
    _login(client, intruder_username)

    assert client.get(f"/api/students/{submission['student_id']}/feedback").status_code == 404
    assert client.get(f"/api/students/{submission['student_id']}/submissions").status_code == 404


def test_unassigned_supervisor_cannot_read_a_submission(client, owned_submission) -> None:
    submission = owned_submission["submission"]
    other_username, _ = _create_user("supervisor", "other-supervisor@example.com")
    _login(client, other_username)

    assert client.get(f"/api/submissions/{submission['id']}").status_code == 404
    assert client.get(f"/api/supervisors/{submission['supervisor_id']}/dashboard").status_code == 404


def test_only_a_supervisor_with_access_can_stage_for_second_brain(client, owned_submission) -> None:
    """Staging downloads files on the institution's behalf, so it is a supervisor action."""
    submission = owned_submission["submission"]
    path = f"/api/submissions/{submission['id']}/references/any-ref/second-brain"

    _login(client, owned_submission["owner_username"])
    assert client.post(path).status_code == 403

    other_username, _ = _create_user("supervisor", "stager@example.com")
    _login(client, other_username)
    assert client.post(path).status_code == 404


def test_second_brain_management_is_staff_only(client, owned_submission) -> None:
    _login(client, owned_submission["owner_username"])
    assert client.get("/api/second-brain/papers").status_code == 403
    assert client.post(
        "/api/second-brain/uploads",
        data={"title": "x"},
        files={"file": ("x.pdf", b"%PDF-1.4", "application/pdf")},
    ).status_code == 403
    # A student may not start AI paper searches for the shared vault.
    assert client.post("/api/second-brain/crawl-jobs", json={"topic": "graph neural networks"}).status_code == 403
    assert client.get("/api/second-brain/crawl-jobs").status_code == 403
    assert client.post("/api/second-brain/crawl-jobs/any-job/stage").status_code == 403


def test_supervisor_cannot_upload_a_version_for_the_student(client, owned_submission) -> None:
    """A draft is the student's own work."""
    submission = owned_submission["submission"]
    _create_user("supervisor", "owner-supervisor@example.com")
    for connection in get_connection():
        row = connection.execute(
            "SELECT username FROM users WHERE email = 'owner-supervisor@example.com'"
        ).fetchone()
    _login(client, row["username"])

    response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "sneaky.docx",
                _docx(["Not the student's work."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 404


def test_only_a_supervisor_records_a_decision(client, owned_submission) -> None:
    """Admin, examiner, and coordinator views must never become decision paths."""
    for role, email in (("admin", "a@example.com"), ("examiner", "e@example.com"), ("programme_coordinator", "c@example.com")):
        username, _ = _create_user(role, email)
        _login(client, username)
        response = client.post(
            "/api/review-queue/any-id/decision",
            json={"decision_type": "approve"},
        )
        assert response.status_code == 403, f"{role} was allowed to decide"


def test_student_cannot_manage_navigation(client, owned_submission) -> None:
    _login(client, owned_submission["owner_username"])
    response = client.post(
        "/api/navigation/items",
        json={
            "label": "Sneaky",
            "route": "/sneaky",
            "page_key": "dashboard",
            "allowed_roles": ["student"],
        },
    )
    assert response.status_code == 403


def test_student_cannot_assign_a_supervisor(client, owned_submission) -> None:
    """Assignment decides who may read a thesis, so it is admin-only."""
    _login(client, owned_submission["owner_username"])
    response = client.post(
        "/api/admin/student-supervisor-assignments",
        json={
            "student_username": "x",
            "supervisor_username": "y",
            "assigned_by_username": "z",
        },
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Right principal still works
# ---------------------------------------------------------------------------


def test_owner_retains_access(client, owned_submission) -> None:
    """The guards must not lock out the people the routes exist for."""
    submission = owned_submission["submission"]
    _login(client, owned_submission["owner_username"])

    assert client.get(f"/api/submissions/{submission['id']}").status_code == 200
    assert client.get(f"/api/submissions/{submission['id']}/analysis").status_code == 200
    assert client.get(f"/api/students/{submission['student_id']}/feedback").status_code == 200
    assert client.get(f"/api/students/{submission['student_id']}/submissions").status_code == 200


def test_assigned_supervisor_retains_access(client, owned_submission) -> None:
    submission = owned_submission["submission"]
    for connection in get_connection():
        row = connection.execute(
            "SELECT username FROM users WHERE email = 'owner-supervisor@example.com'"
        ).fetchone()
        connection.execute(
            "UPDATE users SET password_hash = %s WHERE email = 'owner-supervisor@example.com'",
            (hash_password("Test@12345"),),
        )
    _login(client, row["username"])

    assert client.get(f"/api/submissions/{submission['id']}").status_code == 200
    assert client.get(f"/api/supervisors/{submission['supervisor_id']}/dashboard").status_code == 200
    assert client.get("/api/review-queue").status_code == 200


# ---------------------------------------------------------------------------
# Audit attribution
# ---------------------------------------------------------------------------


def test_analysis_audit_events_record_who_ran_them(client, owned_submission) -> None:
    """Every pipeline event names an actor.

    Analysis events used to be written with a null actor_user_id, so the trail
    could not answer who ran a check. During the flow review a verification run
    appeared in the audit trail that could not be attributed to any call made -
    precisely because nothing recorded the caller.
    """
    submission = owned_submission["submission"]
    owner = owned_submission["owner"]
    _login(client, owned_submission["owner_username"])

    client.post(f"/api/submissions/{submission['id']}/analyze")
    client.post(f"/api/submissions/{submission['id']}/verify-references")

    for connection in get_connection():
        rows = connection.execute(
            """
            SELECT action, actor_user_id
            FROM audit_events
            WHERE action IN ('parsed', 'parse_failed', 'verified_with_crossref', 'risk_routed',
                             'claims_analyzed', 'assessed_reference_plausibility')
            """
        ).fetchall()

    assert rows, "expected pipeline audit events"
    unattributed = [row["action"] for row in rows if row["actor_user_id"] is None]
    assert not unattributed, f"events with no actor: {sorted(set(unattributed))}"
    assert {row["actor_user_id"] for row in rows} == {owner["id"]}


# ---------------------------------------------------------------------------
# "Not analysed yet" must be distinguishable from "you may not see this"
# ---------------------------------------------------------------------------


def test_unanalysed_current_version_is_409_not_404(client, owned_submission) -> None:
    """404 is this API's deliberate unauthorized answer, so it cannot also mean
    "nothing to show yet" - the caller could not tell which, and only one of them
    is something they can act on."""
    submission = owned_submission["submission"]
    _login(client, owned_submission["owner_username"])

    # Resubmit: the new current version is uploaded but never analysed.
    upload = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "revised.docx",
                _docx(["A revised draft."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 200

    response = client.get(f"/api/submissions/{submission['id']}/knowledge-graph")

    assert response.status_code == 409
    assert "has not been analysed yet" in response.json()["detail"]


def test_unauthorized_knowledge_graph_stays_404(client, owned_submission) -> None:
    """The distinction above must not leak existence to someone with no access."""
    submission = owned_submission["submission"]
    intruder_username, _ = _create_user("student", "graph-intruder@example.com")
    _login(client, intruder_username)

    response = client.get(f"/api/submissions/{submission['id']}/knowledge-graph")

    assert response.status_code == 404


def test_evidence_workspace_distinguishes_unanalysed_from_unassigned(
    client, owned_submission
) -> None:
    """Assigned but unanalysed is actionable; unassigned must stay opaque."""
    submission = owned_submission["submission"]
    _login(client, owned_submission["owner_username"])
    client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "revised.docx",
                _docx(["A revised draft."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    for connection in get_connection():
        row = connection.execute(
            "SELECT username FROM users WHERE email = 'owner-supervisor@example.com'"
        ).fetchone()
        connection.execute(
            "UPDATE users SET password_hash = %s WHERE email = 'owner-supervisor@example.com'",
            (hash_password("Test@12345"),),
        )
    supervisor = _login(client, row["username"])

    assigned = client.get(
        f"/api/supervisors/{supervisor['id']}/submissions/{submission['id']}/evidence-workspace"
    )
    assert assigned.status_code == 409
    assert "has not been analysed yet" in assigned.json()["detail"]

    # A submission this supervisor is not assigned to stays a flat 404.
    unassigned = client.get(
        f"/api/supervisors/{supervisor['id']}/submissions/not-a-real-submission/evidence-workspace"
    )
    assert unassigned.status_code == 404
