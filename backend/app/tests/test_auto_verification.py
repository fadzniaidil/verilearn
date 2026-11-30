"""Uploading a version starts the Claude hallucination check by itself.

A student used to upload a draft and then have to know that a separate button
existed to have it checked. A draft nobody checked looks exactly like a clean
one from the supervisor's seat, so these tests pin the three things that make
the automatic run trustworthy:

1. an upload schedules the check and the version says so;
2. a check that cannot run says it could not run, and the submission goes to a
   supervisor rather than sitting quietly as if it had passed;
3. the upload itself still succeeds when the model is unavailable - the draft is
   the student's work and must not be rejected because a check failed.

The model call is stubbed throughout. A test that shells out to the real CLI
would take twenty seconds, answer differently each run, and fail on any machine
without the binary.
"""

import json
import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.connection import get_connection
from app.main import create_app
from app.services.auth import hash_password
from app.services.references.crossref import CrossrefLookup

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")

DRAFT = (
    b"# Automatic Check\n\n"
    b"Supervision load is unevenly distributed across staff (Chen, 2019).\n\n"
    b"References\n\nChen, L. (2019). Completion rates and supervisory load.\n"
)


@pytest.fixture()
def client(tmp_path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    settings.database_url = TEST_DATABASE_URL
    settings.upload_dir = tmp_path / "uploads"
    # Deliberately back on: conftest turns it off for the rest of the suite.
    monkeypatch.setattr(settings, "auto_verify_on_upload", True)

    # One chokepoint for every model call, whichever CLI is selected. Stubbed
    # with a canned, valid response so these tests describe the automation -
    # scheduling, state, failure handling - and not the model's judgement, which
    # is exercised elsewhere and cannot be asserted deterministically anyway.
    def fake_cli(_system_prompt: str, payload: dict, **_kwargs) -> str:
        items = payload.get("items") or payload.get("references") or payload.get("claims") or []
        return json.dumps(
            {
                "assessments": [
                    {
                        "item_index": index,
                        "assessment": "indeterminate",
                        "confidence": 0.4,
                        "signals": ["stubbed in tests"],
                        "explanation": "Stubbed assessment.",
                        "requires_human_review": True,
                        "evidence_ids": [],
                    }
                    for index in range(len(items))
                ]
            }
        )

    # Patched where each caller looked it up, not just where it is defined:
    # both modules did `from ... import run_provider_prompt`, so they hold their
    # own reference and patching the source module alone would miss them.
    monkeypatch.setattr("app.services.ai_settings.run_provider_prompt", fake_cli)
    monkeypatch.setattr(
        "app.services.references.ai_plausibility.run_provider_prompt", fake_cli
    )
    monkeypatch.setattr("app.services.claims.ai_provider.run_provider_prompt", fake_cli)

    # Crossref is stubbed for the same reason as the model: the automatic run
    # calls it per reference, and a test that reaches the live API is slow,
    # flaky, and hangs the suite when the network is unavailable. Returning "not
    # found" is also the interesting case here - an unconfirmed reference is
    # what sends a draft to the AI check and then to a human.
    class _NoCrossrefMatch:
        def lookup_by_doi(self, _doi: str):
            return CrossrefLookup(work=None, raw={})

        def lookup_by_bibliographic(self, _text: str):
            return CrossrefLookup(work=None, raw={})

    monkeypatch.setattr(
        "app.services.references.verification.CrossrefClient",
        lambda: _NoCrossrefMatch(),
    )

    app = create_app()
    with TestClient(app) as test_client:
        for connection in get_connection():
            connection.execute(
                """
                TRUNCATE
                  claim_evidence_results, claims, claim_analysis_runs,
                  learning_policy_applications, audit_events, review_comments,
                  student_supervisor_assignments, student_feedback,
                  expert_decisions, review_queue_items, risk_assessments,
                  rubric_scores, reference_verifications, reference_crawler_papers,
                  crossref_lookup_cache, citations, document_references,
                  parsed_documents, thesis_versions, submissions, users
                RESTART IDENTITY CASCADE
                """
            )
        yield test_client


def _student(client: TestClient) -> dict:
    username = f"student-{uuid4().hex[:8]}"
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES (%s, %s, 'Auto Student', %s, 'student', %s)
            """,
            (
                str(uuid4()),
                username,
                f"{username}@example.com",
                hash_password("Test@12345"),
            ),
        )
    response = client.post(
        "/api/auth/login",
        json={"username": username, "password": "Test@12345"},
    )
    assert response.status_code == 200, response.text
    return response.json()["user"]


def _submission(client: TestClient, student: dict) -> str:
    return client.post(
        "/api/submissions",
        json={
            "title": "Automatic Check",
            "student_name": "Auto Student",
            "student_email": student["email"],
            "supervisor_name": "Auto Supervisor",
            "supervisor_email": f"sup-{uuid4().hex[:8]}@example.com",
        },
    ).json()["id"]


def _upload(client: TestClient, submission_id: str):
    return client.post(
        f"/api/submissions/{submission_id}/versions",
        files={"file": ("draft.md", DRAFT, "text/markdown")},
    )


def test_no_bibliography_is_routed_for_review(client: TestClient) -> None:
    student = _student(client)
    submission_id = _submission(client, student)

    response = client.post(
        f"/api/submissions/{submission_id}/versions",
        files={"file": ("draft.md", b"# Draft\n\nA thesis with no bibliography.\n", "text/markdown")},
    )

    assert response.status_code == 200, response.text
    submission = client.get(f"/api/submissions/{submission_id}").json()
    assert submission["status"] == "review_required"
    assert "scoring" in submission["versions"][-1]["verification_error"]


def test_upload_runs_the_check_without_the_student_asking(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    student = _student(client)
    submission_id = _submission(client, student)

    response = _upload(client, submission_id)

    assert response.status_code == 200, response.text
    # TestClient drains background tasks before returning, so by here the run is
    # finished rather than queued.
    version = client.get(f"/api/submissions/{submission_id}").json()["versions"][-1]
    assert version["verification_state"] == "complete"
    assert version["verification_finished_at"] is not None


def test_a_check_that_cannot_run_says_so_and_routes_for_review(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The rule the product rests on: unchecked is never reported as clean."""
    import app.services.auto_verification as auto

    def explode(*_args, **_kwargs):
        raise RuntimeError("the model host is unreachable")

    monkeypatch.setattr(auto, "run_ai_verification", explode)

    student = _student(client)
    submission_id = _submission(client, student)

    response = _upload(client, submission_id)

    # The upload still succeeds: the draft is the student's work, and a failed
    # check is not a reason to refuse it.
    assert response.status_code == 200, response.text

    submission = client.get(f"/api/submissions/{submission_id}").json()
    version = submission["versions"][-1]

    assert version["verification_state"] == "failed"
    # Plain language, and it says the draft is unverified rather than going quiet.
    assert "not been verified" in version["verification_error"]
    assert submission["status"] == "review_required"


def test_interrupted_runs_do_not_leave_a_spinner_forever(client: TestClient) -> None:
    """A restart mid-run must resolve to 'failed', not stay 'running'.

    A background task lives in the process that started it. Left as 'running'
    the student waits on a check that no longer exists; told it failed, they
    retry.
    """
    from app.services.auto_verification import recover_interrupted_runs

    student = _student(client)
    submission_id = _submission(client, student)
    _upload(client, submission_id)

    for connection in get_connection():
        connection.execute(
            "UPDATE thesis_versions SET verification_state = 'running' WHERE submission_id = %s",
            (submission_id,),
        )

    recover_interrupted_runs()

    version = client.get(f"/api/submissions/{submission_id}").json()["versions"][-1]
    assert version["verification_state"] == "failed"
    assert "restarted" in version["verification_error"]
