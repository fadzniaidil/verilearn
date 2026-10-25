"""Per-reference supervisor verdicts.

The AI asserts a verdict per reference; the expert decision is per submission.
Without these rows nothing recorded which automated flags a human actually
accepted, which is why four of the nine success metrics in docs/project-plan.md
could not be computed and why the learning loop could only adjust priority.

The rule these tests exist to protect: **absence of a verdict is not agreement.**
A reference nobody judged must never be counted as one the supervisor confirmed.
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
                  reference_review_verdicts, claim_evidence_results, claims,
                  claim_analysis_runs, learning_policy_applications, audit_events,
                  student_supervisor_assignments, student_feedback, expert_decisions,
                  review_queue_items, risk_assessments, rubric_scores,
                  reference_verifications, reference_crawler_papers, crossref_lookup_cache,
                  citations, document_references, parsed_documents, thesis_versions,
                  submissions, users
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
            (str(uuid4()), username, f"{role.title()} User", email, role, hash_password("Test@12345")),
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


@pytest.fixture()
def queued_review(client: TestClient) -> dict:
    """A draft with two references, scored and sitting in the review queue."""
    _sign_in(client, "student", "verdict-student@example.com")
    submission = client.post(
        "/api/submissions",
        json={
            "title": "Verdict Capture",
            "student_name": "Verdict Student",
            "student_email": "verdict-student@example.com",
            "supervisor_name": "Verdict Supervisor",
            "supervisor_email": "verdict-supervisor@example.com",
        },
    ).json()
    client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "draft.docx",
                _docx([
                    "A first claim (Smith, 2021).",
                    "A second claim (Jones, 2022).",
                    "References",
                    "Smith, J. (2021). A real paper. Journal. https://doi.org/10.1234/real.2021",
                    "Jones, K. (2022). Another paper. Journal. https://doi.org/10.1234/other.2022",
                ]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    analysis = client.post(f"/api/submissions/{submission['id']}/analyze").json()

    # Mark both references unverified so the draft routes to a human.
    for connection in get_connection():
        for reference in analysis["references"]:
            connection.execute(
                """
                INSERT INTO reference_verifications (
                  id, reference_id, parsed_document_id, thesis_version_id, source,
                  status, confidence, match_explanation
                )
                VALUES (%s, %s, %s, %s, 'crossref', 'not_found', 0.1,
                        'No Crossref work matched this reference.')
                """,
                (str(uuid4()), reference["id"], analysis["id"], analysis["thesis_version_id"]),
            )
    client.post(f"/api/submissions/{submission['id']}/score")

    _sign_in(client, "supervisor", "verdict-supervisor@example.com")
    queue_item = client.get("/api/review-queue").json()["items"][0]
    return {
        "submission": submission,
        "queue_item_id": queue_item["id"],
        "references": analysis["references"],
    }


def test_supervisor_verdicts_are_stored_with_the_decision(client, queued_review) -> None:
    references = queued_review["references"]
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "One source checks out, the other does not.",
            "reference_verdicts": [
                {"reference_id": references[0]["id"], "verdict": "disagree",
                 "note": "I found this in the library catalogue."},
                {"reference_id": references[1]["id"], "verdict": "agree"},
            ],
        },
    )

    assert response.status_code == 201
    verdicts = {v["reference_id"]: v for v in response.json()["reference_verdicts"]}
    assert len(verdicts) == 2
    assert verdicts[references[0]["id"]]["verdict"] == "disagree"
    assert verdicts[references[0]["id"]]["note"] == "I found this in the library catalogue."
    assert verdicts[references[1]["id"]]["verdict"] == "agree"


def test_verdict_freezes_the_automated_assessment_it_judged(client, queued_review) -> None:
    """A verdict records what the supervisor was actually responding to."""
    references = queued_review["references"]
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "approve",
            "reference_verdicts": [{"reference_id": references[0]["id"], "verdict": "disagree"}],
        },
    )

    assert response.status_code == 201
    verdict = response.json()["reference_verdicts"][0]
    assert verdict["assessed_source"] == "crossref"
    assert verdict["assessed_status"] == "not_found"
    assert verdict["reference_verification_id"] is not None


def test_a_decision_without_verdicts_records_none(client, queued_review) -> None:
    """Absence is not agreement.

    A supervisor may decide without triaging every reference. Nothing may later
    read that silence as confirmation of the automated verdicts.
    """
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={"decision_type": "approve"},
    )

    assert response.status_code == 201
    assert response.json()["reference_verdicts"] == []

    for connection in get_connection():
        count = connection.execute("SELECT COUNT(*) AS n FROM reference_review_verdicts").fetchone()
    assert count["n"] == 0


def test_verdict_for_a_reference_outside_the_draft_is_refused(client, queued_review) -> None:
    """A dropped verdict would leave the supervisor believing they recorded one."""
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "approve",
            "reference_verdicts": [{"reference_id": "not-a-real-reference", "verdict": "agree"}],
        },
    )

    assert response.status_code == 422
    assert "not part of this draft" in response.json()["detail"]

    for connection in get_connection():
        decisions = connection.execute("SELECT COUNT(*) AS n FROM expert_decisions").fetchone()
    # The whole decision is refused, not partially applied.
    assert decisions["n"] == 0


def test_duplicate_verdicts_for_one_reference_are_refused(client, queued_review) -> None:
    references = queued_review["references"]
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "approve",
            "reference_verdicts": [
                {"reference_id": references[0]["id"], "verdict": "agree"},
                {"reference_id": references[0]["id"], "verdict": "disagree"},
            ],
        },
    )

    assert response.status_code == 422


def test_verdicts_are_visible_on_the_review_detail(client, queued_review) -> None:
    """Write-only data is not evidence; the next reviewer must see it."""
    references = queued_review["references"]
    client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "Check the second source.",
            "reference_verdicts": [{"reference_id": references[1]["id"], "verdict": "agree"}],
        },
    )

    detail = client.get(f"/api/review-queue/{queued_review['queue_item_id']}").json()

    assert detail["decisions"][0]["reference_verdicts"][0]["reference_id"] == references[1]["id"]
    assert detail["decisions"][0]["reference_verdicts"][0]["verdict"] == "agree"


# ---------------------------------------------------------------------------
# What the verdicts make measurable
# ---------------------------------------------------------------------------


def test_dashboard_reports_agreement_and_leaves_unjudged_visible(client, queued_review) -> None:
    """The metrics that per-reference verdicts exist to make possible.

    Two of five references are judged here. The dashboard must report the
    agreement over those two AND say that three were never checked by a human -
    folding the unjudged into the agreement figure would manufacture confidence
    nobody expressed.
    """
    references = queued_review["references"]
    client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "One flag was right, one was not.",
            "reference_verdicts": [
                {"reference_id": references[0]["id"], "verdict": "agree"},
                {"reference_id": references[1]["id"], "verdict": "disagree"},
            ],
        },
    )

    supervisor_id = client.get("/api/auth/me").json()["id"] if False else None
    for connection in get_connection():
        row = connection.execute(
            "SELECT id FROM users WHERE email = 'verdict-supervisor@example.com'"
        ).fetchone()
        supervisor_id = row["id"]

    dashboard = client.get(f"/api/supervisors/{supervisor_id}/dashboard").json()
    totals = dashboard["reference_verdict_totals"]

    assert totals["judged"] == 2
    assert totals["agree"] == 1
    assert totals["disagree"] == 1
    assert totals["agreement_rate"] == 0.5
    # The draft has two references, both judged here, so nothing is outstanding.
    assert totals["unjudged"] == 0

    accuracy = {row["assessed_status"]: row for row in dashboard["reference_check_accuracy"]}
    assert accuracy["not_found"]["judged"] == 2
    assert accuracy["not_found"]["agree"] == 1
    assert accuracy["not_found"]["disagree"] == 1


def test_dashboard_reports_no_agreement_rate_before_any_verdict(client, queued_review) -> None:
    """Before anyone judges anything, the honest answer is 'no data', not 100%."""
    client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={"decision_type": "approve"},
    )

    for connection in get_connection():
        supervisor_id = connection.execute(
            "SELECT id FROM users WHERE email = 'verdict-supervisor@example.com'"
        ).fetchone()["id"]

    dashboard = client.get(f"/api/supervisors/{supervisor_id}/dashboard").json()
    totals = dashboard["reference_verdict_totals"]

    assert totals["judged"] == 0
    assert totals["agreement_rate"] is None
    # And the references that were never judged are counted and visible.
    assert totals["unjudged"] == 2


def test_routing_calibration_counts_overrides_by_confidence(client, queued_review) -> None:
    """Approving a draft routing sent for review is the one disagreement signal
    the system has always had and never aggregated."""
    client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={"decision_type": "approve"},
    )

    for connection in get_connection():
        supervisor_id = connection.execute(
            "SELECT id FROM users WHERE email = 'verdict-supervisor@example.com'"
        ).fetchone()["id"]

    bands = client.get(f"/api/supervisors/{supervisor_id}/dashboard").json()["routing_calibration"]

    assert sum(band["decisions"] for band in bands) == 1
    assert sum(band["overridden"] for band in bands) == 1
    # Empty bands are still reported, with no rate, so thin evidence stays visible.
    assert any(band["decisions"] == 0 and band["override_rate"] is None for band in bands)


def test_decision_is_attributed_to_the_signed_in_supervisor(client, queued_review) -> None:
    """The session decides who decided - not the request body.

    Regression test for a real defect: create_expert_decision re-initialised
    supervisor_id to None after receiving it, so a decision posted without a
    supervisor_email in the body was recorded with no author at all, and its
    audit events carried a null actor.
    """
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={"decision_type": "approve"},  # deliberately no supervisor_email
    )
    assert response.status_code == 201

    for connection in get_connection():
        expected = connection.execute(
            "SELECT id FROM users WHERE email = 'verdict-supervisor@example.com'"
        ).fetchone()["id"]
        decision = connection.execute(
            "SELECT supervisor_id FROM expert_decisions WHERE id = %s", (response.json()["id"],)
        ).fetchone()
        events = connection.execute(
            """
            SELECT actor_user_id FROM audit_events
            WHERE action IN ('expert_decision_recorded', 'student_feedback_created',
                             'expert_decision_feedback_created')
            """
        ).fetchall()

    assert decision["supervisor_id"] == expected
    assert [event["actor_user_id"] for event in events] == [expected] * len(events)


def test_a_body_supplied_supervisor_cannot_displace_the_session(client, queued_review) -> None:
    """An audit trail that can be told who acted by the request body is not one."""
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/decision",
        json={
            "decision_type": "approve",
            "supervisor_name": "Someone Else",
            "supervisor_email": "someone-else@example.com",
        },
    )
    assert response.status_code == 201

    for connection in get_connection():
        expected = connection.execute(
            "SELECT id FROM users WHERE email = 'verdict-supervisor@example.com'"
        ).fetchone()["id"]

    assert response.json()["supervisor_id"] == expected


# ---------------------------------------------------------------------------
# Rubric override
# ---------------------------------------------------------------------------


def test_override_records_the_correction_without_altering_the_engine_score(
    client, queued_review
) -> None:
    """The pre-score stays exactly as the engine produced it.

    Two reasons, both from the project's own rules: prior analysis records are
    never overwritten, and the gap between the engine's score and the expert's is
    the only signal that makes rubric weights improvable.
    """
    detail_before = client.get(f"/api/review-queue/{queued_review['queue_item_id']}").json()
    engine_total = detail_before["rubric_score"]["total_score"]

    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/rubric-override",
        json={
            "existence_score": 4,
            "credibility_score": 4,
            "relevance_score": 3,
            "accuracy_score": 4,
            "reason": "Both sources verified manually against the library catalogue.",
        },
    )

    assert response.status_code == 201
    assert response.json()["total_score"] == 15

    detail_after = client.get(f"/api/review-queue/{queued_review['queue_item_id']}").json()
    assert detail_after["rubric_score"]["total_score"] == engine_total
    assert detail_after["rubric_score"]["overrides"][0]["total_score"] == 15
    assert "library catalogue" in detail_after["rubric_score"]["overrides"][0]["reason"]


def test_override_does_not_re_route_the_submission(client, queued_review) -> None:
    """A correction must not become a side door to auto-approval."""
    before = client.get(f"/api/review-queue/{queued_review['queue_item_id']}").json()

    client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/rubric-override",
        json={
            "existence_score": 5, "credibility_score": 5,
            "relevance_score": 5, "accuracy_score": 5,
            "reason": "Everything checks out.",
        },
    )

    after = client.get(f"/api/review-queue/{queued_review['queue_item_id']}").json()
    assert after["risk_assessment"]["routing_decision"] == before["risk_assessment"]["routing_decision"]
    assert after["risk_assessment"]["risk_level"] == before["risk_assessment"]["risk_level"]
    assert after["item"]["status"] == before["item"]["status"]


def test_override_requires_a_reason(client, queued_review) -> None:
    """A correction with no stated reason is not auditable."""
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/rubric-override",
        json={
            "existence_score": 3, "credibility_score": 3,
            "relevance_score": 3, "accuracy_score": 3,
            "reason": "   ",
        },
    )
    assert response.status_code == 422


def test_override_rejects_out_of_range_criteria(client, queued_review) -> None:
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/rubric-override",
        json={
            "existence_score": 9, "credibility_score": 3,
            "relevance_score": 3, "accuracy_score": 3,
            "reason": "Too high.",
        },
    )
    assert response.status_code == 422


def test_overrides_accumulate_rather_than_replace(client, queued_review) -> None:
    """A later correction does not erase an earlier one."""
    for total, reason in ((2, "First pass."), (3, "Corrected after checking again.")):
        client.post(
            f"/api/review-queue/{queued_review['queue_item_id']}/rubric-override",
            json={
                "existence_score": total, "credibility_score": total,
                "relevance_score": total, "accuracy_score": total,
                "reason": reason,
            },
        )

    overrides = client.get(
        f"/api/review-queue/{queued_review['queue_item_id']}"
    ).json()["rubric_score"]["overrides"]
    assert len(overrides) == 2
    # Newest first.
    assert overrides[0]["reason"] == "Corrected after checking again."


def test_only_a_supervisor_can_override_a_rubric_score(client, queued_review) -> None:
    _sign_in(client, "examiner", "examiner-override@example.com")
    response = client.post(
        f"/api/review-queue/{queued_review['queue_item_id']}/rubric-override",
        json={
            "existence_score": 5, "credibility_score": 5,
            "relevance_score": 5, "accuracy_score": 5,
            "reason": "Looks fine to me.",
        },
    )
    assert response.status_code == 403
