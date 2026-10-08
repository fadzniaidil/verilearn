"""An unrun check must never read as a check that found nothing wrong.

This is the system's core safety property. It has always held in the database -
a failed plausibility run records `ai_plausibility_unavailable` - and until now
the review screen gave no sign of it, so a supervisor could believe references
had been checked when they had not.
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
                  reference_review_verdicts, rubric_score_overrides, claim_evidence_results,
                  claims, claim_analysis_runs, learning_policy_applications, audit_events,
                  student_supervisor_assignments, student_feedback, expert_decisions,
                  review_queue_items, risk_assessments, rubric_scores, reference_verifications,
                  reference_crawler_papers, crossref_lookup_cache, citations,
                  document_references, parsed_documents, thesis_versions, submissions, users
                RESTART IDENTITY CASCADE
                """
            )
        yield test_client

    settings.database_url = original_database_url
    settings.upload_dir = original_upload_dir


def _sign_in(client: TestClient, role: str, email: str) -> dict:
    username = f"{role}-{uuid4().hex[:8]}"
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (email) DO UPDATE
              SET username = EXCLUDED.username, password_hash = EXCLUDED.password_hash
            """,
            (str(uuid4()), username, role.title(), email, role, hash_password("Test@12345")),
        )
    response = client.post("/api/auth/login", json={"username": username, "password": "Test@12345"})
    assert response.status_code == 200, response.text
    return response.json()["user"]


def _docx(paragraphs: list[str]) -> bytes:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _queued_case(client: TestClient, *, plausibility: str | None, ai_flags: str = "[]") -> str:
    """A routed case whose single reference Crossref could not confirm."""
    _sign_in(client, "student", "coverage-student@example.com")
    submission_id = client.post(
        "/api/submissions",
        json={
            "title": "Coverage",
            "student_name": "Coverage Student",
            "student_email": "coverage-student@example.com",
            "supervisor_name": "Coverage Supervisor",
            "supervisor_email": "coverage-supervisor@example.com",
        },
    ).json()["id"]
    client.post(
        f"/api/submissions/{submission_id}/versions",
        files={
            "file": (
                "draft.docx",
                _docx(["A claim (Karpova, 2021).", "References", "Karpova, E. (2021). A source. Journal."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    analysis = client.post(f"/api/submissions/{submission_id}/analyze").json()
    for connection in get_connection():
        for reference in analysis["references"]:
            connection.execute(
                """
                INSERT INTO reference_verifications (
                  id, reference_id, parsed_document_id, thesis_version_id, source,
                  status, confidence, match_explanation
                )
                VALUES (%s, %s, %s, %s, 'crossref', 'not_found', 0.1, 'no match')
                """,
                (str(uuid4()), reference["id"], analysis["id"], analysis["thesis_version_id"]),
            )
            if plausibility is not None:
                connection.execute(
                    """
                    INSERT INTO reference_verifications (
                      id, reference_id, parsed_document_id, thesis_version_id, source,
                      status, confidence, match_explanation, uncertainty_flags
                    )
                    VALUES (%s, %s, %s, %s, 'ai_plausibility', %s, 0.5, 'assessed', %s::jsonb)
                    """,
                    (str(uuid4()), reference["id"], analysis["id"], analysis["thesis_version_id"],
                     plausibility, ai_flags),
                )
    client.post(f"/api/submissions/{submission_id}/score")
    _sign_in(client, "supervisor", "coverage-supervisor@example.com")
    return client.get("/api/review-queue").json()["items"][0]["id"]


def test_an_assessment_that_never_ran_is_counted_as_missing(client: TestClient) -> None:
    """No fabrication check at all - the silent-skip case ARCHITECTURE.md warns about."""
    queue_item_id = _queued_case(client, plausibility=None)

    coverage = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage["reference_count"] == 1
    assert coverage["unconfirmed_count"] == 1
    assert coverage["fabrication_check_missing_count"] == 1


def test_an_assessment_that_failed_is_counted_as_missing(client: TestClient) -> None:
    """A check that could not run is not a check that found nothing wrong.

    It is stored as `indeterminate` plus a flag, which without this would look
    identical to a genuine "cannot tell either way".
    """
    queue_item_id = _queued_case(
        client,
        plausibility="indeterminate",
        ai_flags='["ai_plausibility_unavailable", "requires_human_review"]',
    )

    coverage = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage["fabrication_check_missing_count"] == 1


def test_a_completed_assessment_is_not_counted_as_missing(client: TestClient) -> None:
    """Genuine uncertainty is a result, not an absence."""
    queue_item_id = _queued_case(client, plausibility="indeterminate")

    coverage = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage["unconfirmed_count"] == 1
    assert coverage["fabrication_check_missing_count"] == 0


# ---------------------------------------------------------------------------
# Evidence packet
# ---------------------------------------------------------------------------


def test_evidence_packet_carries_the_whole_record(client: TestClient) -> None:
    """An appeal needs the record in one readable place."""
    queue_item_id = _queued_case(client, plausibility="likely_fabricated")
    client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={"decision_type": "revision_required", "comments": "Replace the flagged source."},
    )
    submission_id = client.get(f"/api/review-queue/{queue_item_id}").json()["item"]["submission_id"]

    packet = client.get(f"/api/submissions/{submission_id}/evidence-packet").json()

    assert packet["title"] == "Coverage"
    assert packet["version_number"] == 1
    assert packet["parsed_document"]["references"]
    assert packet["rubric_score"]["total_score"] >= 0
    assert packet["risk_assessment"]["routing_decision"] == "human_review_required"
    assert packet["decisions"][0]["decision"]["decision_type"] == "revision_required"
    # Each decision names the version it judged: decisions are submission-wide
    # while the analysis above is scoped to one version.
    assert packet["decisions"][0]["thesis_version_number"] == 1
    # The trail carries who acted, not just what happened.
    actions = [entry["action"] for entry in packet["audit_trail"]]
    assert "uploaded" in actions
    assert "expert_decision_recorded" in actions


def test_evidence_packet_reports_what_was_never_recorded_as_absent(client: TestClient) -> None:
    """Nothing is recomputed to fill a gap.

    A packet that re-ran analysis would show a different answer from the one the
    decision was made on - which is the thing it exists to prevent.
    """
    _sign_in(client, "student", "packet-student@example.com")
    submission_id = client.post(
        "/api/submissions",
        json={
            "title": "Unanalysed",
            "student_name": "Packet Student",
            "student_email": "packet-student@example.com",
            "supervisor_name": "Packet Supervisor",
            "supervisor_email": "packet-supervisor@example.com",
        },
    ).json()["id"]
    client.post(
        f"/api/submissions/{submission_id}/versions",
        files={
            "file": (
                "draft.docx",
                _docx(["No references at all."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    packet = client.get(f"/api/submissions/{submission_id}/evidence-packet").json()

    assert packet["parsed_document"] is None
    assert packet["rubric_score"] is None
    assert packet["risk_assessment"] is None
    assert packet["decisions"] == []


def test_evidence_packet_audit_trail_is_stably_ordered(client: TestClient) -> None:
    """Events written in one transaction share a timestamp to the microsecond.

    Without a tiebreak the same packet could list them differently on each
    export, which is not a record anyone can cite.
    """
    queue_item_id = _queued_case(client, plausibility="likely_fabricated")
    client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={"decision_type": "approve"},
    )
    submission_id = client.get(f"/api/review-queue/{queue_item_id}").json()["item"]["submission_id"]

    first = client.get(f"/api/submissions/{submission_id}/evidence-packet").json()["audit_trail"]
    second = client.get(f"/api/submissions/{submission_id}/evidence-packet").json()["audit_trail"]

    assert [entry["entity_id"] for entry in first] == [entry["entity_id"] for entry in second]


def test_evidence_packet_is_scoped_to_people_who_may_see_the_submission(client: TestClient) -> None:
    queue_item_id = _queued_case(client, plausibility=None)
    submission_id = client.get(f"/api/review-queue/{queue_item_id}").json()["item"]["submission_id"]

    _sign_in(client, "student", "packet-intruder@example.com")

    assert client.get(f"/api/submissions/{submission_id}/evidence-packet").status_code == 404


# ---------------------------------------------------------------------------
# Provider state: the administrator's choice vs the host's capability
# ---------------------------------------------------------------------------


def test_provider_state_is_disabled_when_the_administrator_turned_it_off(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Switched off deliberately is not a fault, and must not read like one."""
    from app.services.review import coverage
    from app.services.ai_settings import RuntimeAIConfig

    monkeypatch.setattr(
        coverage, "load_runtime_ai_config",
        lambda connection: RuntimeAIConfig(provider="claude_cli", model="m", enabled=False),
    )
    queue_item_id = _queued_case(client, plausibility=None)

    coverage_payload = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage_payload["ai_provider_state"] == "disabled"


def test_provider_state_is_unavailable_when_the_binary_is_missing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Switched on but unrunnable is a deployment fault, and says so.

    This is the case a single `ready` boolean could not express: it produced the
    same sentence as a deliberate switch-off.
    """
    from app.services.review import coverage
    from app.services.ai_settings import RuntimeAIConfig

    monkeypatch.setattr(
        coverage, "load_runtime_ai_config",
        lambda connection: RuntimeAIConfig(provider="claude_cli", model="m", enabled=True),
    )
    monkeypatch.setattr(coverage, "cli_binary_available", lambda: False)
    queue_item_id = _queued_case(client, plausibility=None)

    coverage_payload = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage_payload["ai_provider_state"] == "unavailable"


def test_provider_state_is_ready_when_enabled_and_resolvable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services.review import coverage
    from app.services.ai_settings import RuntimeAIConfig

    monkeypatch.setattr(
        coverage, "load_runtime_ai_config",
        lambda connection: RuntimeAIConfig(provider="claude_cli", model="m", enabled=True),
    )
    monkeypatch.setattr(coverage, "cli_binary_available", lambda: True)
    queue_item_id = _queued_case(client, plausibility="indeterminate")

    coverage_payload = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage_payload["ai_provider_state"] == "ready"


def test_missing_count_is_historical_and_survives_re_enabling(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Turning the provider back on must not silently clean past drafts.

    `ai_provider_state` is current state; fabrication_check_missing_count is what
    actually happened to this submission. If the banner keyed only off the former,
    flipping the admin toggle would erase the warning on every draft analysed
    while it was off.
    """
    from app.services.review import coverage
    from app.services.ai_settings import RuntimeAIConfig

    monkeypatch.setattr(coverage, "cli_binary_available", lambda: True)
    monkeypatch.setattr(
        coverage, "load_runtime_ai_config",
        lambda connection: RuntimeAIConfig(provider="claude_cli", model="m", enabled=True),
    )
    # Analysed with no fabrication assessment recorded at all.
    queue_item_id = _queued_case(client, plausibility=None)

    coverage_payload = client.get(f"/api/review-queue/{queue_item_id}").json()["check_coverage"]

    assert coverage_payload["ai_provider_state"] == "ready"
    assert coverage_payload["fabrication_check_missing_count"] == 1
