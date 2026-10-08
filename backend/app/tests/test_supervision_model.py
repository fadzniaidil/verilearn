"""One main supervisor decides; co-supervisors advise.

The supervision model is many-to-many in both directions - a supervisor carries
many students, a student carries many submissions - with exactly one supervisor
per student holding academic authority. These tests pin the three rules that
follow from that, because each one is an access decision that would otherwise
only show up as a supervisor doing something they should not be able to do:

1. a student has at most one active main supervisor;
2. a co-supervisor reads the same evidence as the main supervisor, but cannot
   decide, override, or re-run analysis;
3. a co-supervisor can comment, and the comment records that it came from an
   adviser rather than from the person who decides.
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

    settings.database_url = original_database_url
    settings.upload_dir = original_upload_dir


def _create_user(role: str, email: str) -> str:
    username = f"{role}-{uuid4().hex[:8]}"
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                str(uuid4()),
                username,
                f"{role.title()} {email.split('@')[0]}",
                email,
                role,
                hash_password("Test@12345"),
            ),
        )
    return username


def _login(client: TestClient, username: str) -> dict:
    response = client.post(
        "/api/auth/login",
        json={"username": username, "password": "Test@12345"},
    )
    assert response.status_code == 200, response.text
    return response.json()["user"]


def _assign(
    client: TestClient,
    *,
    admin_username: str,
    student_username: str,
    supervisor_username: str,
    role: str | None = None,
):
    _login(client, admin_username)
    payload = {
        "student_username": student_username,
        "supervisor_username": supervisor_username,
        "assigned_by_username": admin_username,
    }
    if role is not None:
        payload["role"] = role
    return client.post("/api/admin/student-supervisor-assignments", json=payload)


def _docx(paragraphs: list[str]) -> bytes:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.fixture()
def supervised_submission(client: TestClient) -> dict:
    """A student with a main and a co-supervisor, and one routed submission."""
    admin = _create_user("admin", "model-admin@example.com")
    student = _create_user("student", "model-student@example.com")
    main = _create_user("supervisor", "model-main@example.com")
    co = _create_user("supervisor", "model-co@example.com")

    assert _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=main,
        role="main",
    ).status_code == 201
    assert _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=co,
        role="co",
    ).status_code == 201

    _login(client, student)
    submission = client.post(
        "/api/submissions",
        json={
            "title": "Supervision Model Fixture",
            "student_name": "Model Student",
            "student_email": "model-student@example.com",
        },
    ).json()
    client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "draft.docx",
                _docx(["A claim (Smith, 2021).", "References", "Smith, J. (2021). A paper."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    client.post(f"/api/submissions/{submission['id']}/analyze")
    client.post(f"/api/submissions/{submission['id']}/score")

    return {
        "admin": admin,
        "student": student,
        "main": main,
        "co": co,
        "submission": submission,
    }


def _queue_item_id(client: TestClient, supervisor_username: str, submission_id: str) -> str | None:
    _login(client, supervisor_username)
    items = client.get("/api/review-queue").json()["items"]
    for item in items:
        if item["submission_id"] == submission_id:
            return item["id"]
    return None


# ---------------------------------------------------------------------------
# Rule 1: one active main supervisor per student
# ---------------------------------------------------------------------------


def test_first_assignment_becomes_main_and_second_becomes_co(client: TestClient) -> None:
    """Omitting the role does the obvious thing without ever displacing anyone."""
    admin = _create_user("admin", "auto-admin@example.com")
    student = _create_user("student", "auto-student@example.com")
    first = _create_user("supervisor", "auto-first@example.com")
    second = _create_user("supervisor", "auto-second@example.com")

    assert _assign(
        client, admin_username=admin, student_username=student, supervisor_username=first
    ).json()["role"] == "main"
    assert _assign(
        client, admin_username=admin, student_username=student, supervisor_username=second
    ).json()["role"] == "co"


def test_second_main_supervisor_is_refused_by_name(client: TestClient) -> None:
    """Moving academic authority is deliberate, not a side effect of an assignment."""
    admin = _create_user("admin", "conflict-admin@example.com")
    student = _create_user("student", "conflict-student@example.com")
    sitting = _create_user("supervisor", "conflict-sitting@example.com")
    challenger = _create_user("supervisor", "conflict-challenger@example.com")

    _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=sitting,
        role="main",
    )
    response = _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=challenger,
        role="main",
    )

    assert response.status_code == 409
    # The refusal names who holds the role, so the admin knows what to retire.
    assert sitting in response.json()["detail"]


def test_student_sees_main_supervisor_first(client: TestClient, supervised_submission) -> None:
    student = supervised_submission["student"]
    user = _login(client, student)

    supervisors = client.get(f"/api/students/{user['id']}/supervisors").json()["supervisors"]

    assert [s["role"] for s in supervisors] == ["main", "co"]


def test_submission_is_stamped_with_the_main_supervisor(
    client: TestClient, supervised_submission
) -> None:
    """Not merely 'a' supervisor: the column the decision route authorizes against."""
    main = _login(client, supervised_submission["main"])
    _login(client, supervised_submission["student"])
    submission = client.get(f"/api/submissions/{supervised_submission['submission']['id']}").json()

    assert submission["supervisor_id"] == main["id"]


# ---------------------------------------------------------------------------
# Rule 2: a co-supervisor reads everything and decides nothing
# ---------------------------------------------------------------------------


def test_co_supervisor_sees_the_item_labelled_as_advisory(
    client: TestClient, supervised_submission
) -> None:
    submission_id = supervised_submission["submission"]["id"]

    main_item = _queue_item_id(client, supervised_submission["main"], submission_id)
    assert main_item is not None

    _login(client, supervised_submission["co"])
    items = client.get("/api/review-queue").json()["items"]
    mine = [item for item in items if item["submission_id"] == submission_id]

    assert len(mine) == 1
    assert mine[0]["viewer_role"] == "co"
    # Same item, same evidence - the difference is authority, not visibility.
    assert mine[0]["id"] == main_item
    assert client.get(f"/api/review-queue/{main_item}").status_code == 200


def test_co_supervisor_cannot_decide_or_override(
    client: TestClient, supervised_submission
) -> None:
    submission_id = supervised_submission["submission"]["id"]
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)

    _login(client, supervised_submission["co"])
    decision = client.post(
        f"/api/review-queue/{item_id}/decision",
        json={"decision_type": "approve"},
    )
    override = client.post(
        f"/api/review-queue/{item_id}/rubric-override",
        json={
            "existence_score": 5,
            "credibility_score": 5,
            "relevance_score": 5,
            "accuracy_score": 5,
            "reason": "An adviser should not be able to do this.",
        },
    )

    # 403, not 404: the co-supervisor can already see this item, so hiding it
    # would be a lie. They are told which action is theirs instead.
    assert decision.status_code == 403
    assert "main supervisor" in decision.json()["detail"]
    assert override.status_code == 403


def test_co_supervisor_cannot_rerun_analysis(
    client: TestClient, supervised_submission
) -> None:
    """Re-running rewrites the evidence the deciding supervisor is reading."""
    submission_id = supervised_submission["submission"]["id"]

    _login(client, supervised_submission["co"])
    assert client.get(f"/api/submissions/{submission_id}").status_code == 200
    assert client.post(f"/api/submissions/{submission_id}/analyze").status_code == 404


def test_main_supervisor_can_decide(client: TestClient, supervised_submission) -> None:
    submission_id = supervised_submission["submission"]["id"]
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)

    response = client.post(
        f"/api/review-queue/{item_id}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "Two references could not be confirmed.",
        },
    )

    assert response.status_code == 201


# ---------------------------------------------------------------------------
# Rule 3: a co-supervisor advises in writing
# ---------------------------------------------------------------------------


def test_co_supervisor_comment_is_recorded_as_advisory(
    client: TestClient, supervised_submission
) -> None:
    submission_id = supervised_submission["submission"]["id"]
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)

    _login(client, supervised_submission["co"])
    created = client.post(
        f"/api/review-queue/{item_id}/comments",
        json={"body": "  Reference 3 looks fabricated to me.  "},
    )

    assert created.status_code == 201
    comment = created.json()
    assert comment["author_role"] == "co"
    assert comment["body"] == "Reference 3 looks fabricated to me."

    # The main supervisor reads it beside the evidence, on the same screen where
    # the decision is made - that is the whole point of the advisory path.
    detail = _login(client, supervised_submission["main"]) and client.get(
        f"/api/review-queue/{item_id}"
    ).json()
    assert [c["body"] for c in detail["comments"]] == ["Reference 3 looks fabricated to me."]
    assert detail["item"]["viewer_role"] == "main"


def test_blank_comment_is_refused(client: TestClient, supervised_submission) -> None:
    submission_id = supervised_submission["submission"]["id"]
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)

    _login(client, supervised_submission["co"])
    response = client.post(f"/api/review-queue/{item_id}/comments", json={"body": "   "})

    assert response.status_code == 422


def test_unrelated_supervisor_cannot_read_or_comment(
    client: TestClient, supervised_submission
) -> None:
    submission_id = supervised_submission["submission"]["id"]
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)

    outsider = _create_user("supervisor", "outsider@example.com")
    _login(client, outsider)

    assert client.get(f"/api/review-queue/{item_id}/comments").status_code == 404
    assert client.post(
        f"/api/review-queue/{item_id}/comments",
        json={"body": "I should not be here."},
    ).status_code == 404


# ---------------------------------------------------------------------------
# Rule 4: authority moves by promotion, and assignments retire rather than vanish
# ---------------------------------------------------------------------------


def _assignments(client: TestClient, admin_username: str, student_username: str) -> list[dict]:
    _login(client, admin_username)
    response = client.get(
        "/api/admin/student-supervisor-assignments",
        params={"student_username": student_username},
    )
    assert response.status_code == 200, response.text
    return response.json()["assignments"]


def _patch(client: TestClient, admin_username: str, assignment_id: str, **body):
    _login(client, admin_username)
    return client.patch(
        f"/api/admin/student-supervisor-assignments/{assignment_id}",
        json=body,
    )


def test_promoting_a_co_supervisor_demotes_the_sitting_main(
    client: TestClient, supervised_submission
) -> None:
    """The supported way to move academic authority: one call, one transaction."""
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]

    before = _assignments(client, admin, student)
    co_assignment = next(a for a in before if a["role"] == "co")

    response = _patch(client, admin, co_assignment["id"], role="main")
    assert response.status_code == 200
    assert response.json()["role"] == "main"

    after = {a["supervisor_username"]: a["role"] for a in _assignments(client, admin, student)}
    assert after[supervised_submission["co"]] == "main"
    assert after[supervised_submission["main"]] == "co"


def test_promotion_moves_who_can_decide(client: TestClient, supervised_submission) -> None:
    """The point of the promotion: authority follows it on the next submission.

    The existing submission keeps pointing at the supervisor stamped when it was
    created - reassigning a student must not move responsibility for work already
    under review.
    """
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]
    submission_id = supervised_submission["submission"]["id"]

    co_assignment = next(a for a in _assignments(client, admin, student) if a["role"] == "co")
    _patch(client, admin, co_assignment["id"], role="main")

    # The decided-on-creation stamp is untouched.
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)
    assert item_id is not None

    # A new submission goes to the newly promoted supervisor.
    promoted = _login(client, supervised_submission["co"])
    _login(client, student)
    fresh = client.post(
        "/api/submissions",
        json={
            "title": "After The Promotion",
            "student_name": "Model Student",
            "student_email": "model-student@example.com",
        },
    ).json()
    assert fresh["supervisor_id"] == promoted["id"]


def test_demoting_the_main_supervisor_alone_is_refused(
    client: TestClient, supervised_submission
) -> None:
    """Refused with the step that works, not a bare no."""
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]
    main_assignment = next(
        a for a in _assignments(client, admin, student) if a["role"] == "main"
    )

    response = _patch(client, admin, main_assignment["id"], role="co")

    assert response.status_code == 409
    assert "Promote another supervisor" in response.json()["detail"]


def test_retiring_the_main_while_advisers_remain_is_refused(
    client: TestClient, supervised_submission
) -> None:
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]
    main_assignment = next(
        a for a in _assignments(client, admin, student) if a["role"] == "main"
    )

    response = _patch(client, admin, main_assignment["id"], is_active=False)

    assert response.status_code == 409
    assert supervised_submission["co"] in response.json()["detail"]


def test_a_co_supervisor_can_be_retired_and_loses_access(
    client: TestClient, supervised_submission
) -> None:
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]
    submission_id = supervised_submission["submission"]["id"]
    item_id = _queue_item_id(client, supervised_submission["main"], submission_id)

    _login(client, supervised_submission["co"])
    assert client.get(f"/api/review-queue/{item_id}").status_code == 200

    co_assignment = next(a for a in _assignments(client, admin, student) if a["role"] == "co")
    assert _patch(client, admin, co_assignment["id"], is_active=False).status_code == 200

    _login(client, supervised_submission["co"])
    assert client.get(f"/api/review-queue/{item_id}").status_code == 404


def test_retiring_the_last_supervisor_is_allowed(client: TestClient) -> None:
    """Otherwise removing a student's only supervisor would be a dead end."""
    admin = _create_user("admin", "solo-admin@example.com")
    student = _create_user("student", "solo-student@example.com")
    only = _create_user("supervisor", "solo-supervisor@example.com")
    _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=only,
        role="main",
    )

    assignment = _assignments(client, admin, student)[0]
    response = _patch(client, admin, assignment["id"], is_active=False)

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_a_retired_assignment_is_kept_and_can_be_restored(client: TestClient) -> None:
    """Retiring is not deleting: decisions already taken point back through it."""
    admin = _create_user("admin", "restore-admin@example.com")
    student = _create_user("student", "restore-student@example.com")
    supervisor = _create_user("supervisor", "restore-supervisor@example.com")
    _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=supervisor,
        role="main",
    )

    assignment = _assignments(client, admin, student)[0]
    _patch(client, admin, assignment["id"], is_active=False)

    # Still listed, so the history of who was answerable survives.
    retired = _assignments(client, admin, student)
    assert len(retired) == 1
    assert retired[0]["is_active"] is False

    restored = _patch(client, admin, assignment["id"], is_active=True, role="main")
    assert restored.status_code == 200
    assert restored.json()["is_active"] is True
    assert restored.json()["role"] == "main"


def test_empty_update_is_refused(client: TestClient, supervised_submission) -> None:
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]
    assignment = _assignments(client, admin, student)[0]

    assert _patch(client, admin, assignment["id"]).status_code == 422


def test_only_an_admin_can_change_an_assignment(
    client: TestClient, supervised_submission
) -> None:
    admin = supervised_submission["admin"]
    student = supervised_submission["student"]
    assignment = _assignments(client, admin, student)[0]

    for username in (supervised_submission["main"], supervised_submission["student"]):
        _login(client, username)
        assert client.patch(
            f"/api/admin/student-supervisor-assignments/{assignment['id']}",
            json={"role": "co"},
        ).status_code == 403
        assert client.get(
            "/api/admin/student-supervisor-assignments",
            params={"student_username": student},
        ).status_code == 403


def test_unknown_assignment_is_not_found(client: TestClient, supervised_submission) -> None:
    response = _patch(client, supervised_submission["admin"], str(uuid4()), role="co")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# The whole cycle, with two submissions and two supervisors
# ---------------------------------------------------------------------------


def _submit(client: TestClient, title: str, paragraphs: list[str]) -> dict:
    """Create a submission, upload a first version, analyse and score it."""
    submission = client.post(
        "/api/submissions",
        json={
            "title": title,
            "student_name": "Model Student",
            "student_email": "model-student@example.com",
        },
    ).json()
    upload = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "draft.docx",
                _docx(paragraphs),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 200, upload.text
    assert client.post(f"/api/submissions/{submission['id']}/analyze").status_code == 200
    scored = client.post(f"/api/submissions/{submission['id']}/score")
    assert scored.status_code == 200, scored.text
    return {"submission": submission, "scoring": scored.json()}


def test_full_cycle_two_submissions_main_and_co_supervisor(client: TestClient) -> None:
    """One student, two theses, a main supervisor and a co-supervisor, end to end.

    This is the shape the product is actually used in, and it is the one place
    the separate rules meet: many submissions per student, many students per
    supervisor, exactly one supervisor who decides, and a revision that stays a
    version rather than becoming a second record. Each of those is covered
    individually above; this asserts they still hold when run together.
    """
    admin = _create_user("admin", "cycle-admin@example.com")
    student = _create_user("student", "model-student@example.com")
    main = _create_user("supervisor", "cycle-main@example.com")
    co = _create_user("supervisor", "cycle-co@example.com")

    # --- Stage 0: supervision is assigned before anything can be submitted ---
    assert _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=main,
        role="main",
    ).status_code == 201
    assert _assign(
        client,
        admin_username=admin,
        student_username=student,
        supervisor_username=co,
        role="co",
    ).status_code == 201

    # --- Stage 1: the student files two distinct theses ---
    student_user = _login(client, student)
    first = _submit(
        client,
        "Detecting Fabricated Citations",
        ["A claim (Smith, 2021).", "References", "Smith, J. (2021). A paper."],
    )
    second = _submit(
        client,
        "Supervisor Workload Modelling",
        ["Another claim (Jones, 2020).", "References", "Jones, A. (2020). Other work."],
    )

    listed = client.get(f"/api/students/{student_user['id']}/submissions").json()
    assert len(listed["items"]) == 2

    # Both carry the main supervisor - not "a" supervisor, and not the co.
    main_user = _login(client, main)
    _login(client, student)
    for entry in (first, second):
        detail = client.get(f"/api/submissions/{entry['submission']['id']}").json()
        assert detail["supervisor_id"] == main_user["id"]

    # --- Stage 4: both were routed, so both reach the queue ---
    routed = [
        entry for entry in (first, second)
        if entry["scoring"]["review_queue_item"] is not None
    ]
    # Both, not "at least one": these drafts carry unverifiable references, so a
    # queue with only one item would mean routing had quietly stopped treating
    # unconfirmed sources as review-worthy - which is the rule the whole product
    # rests on.
    assert len(routed) == 2, [e["scoring"]["risk_assessment"]["routing_decision"] for e in (first, second)]

    # --- Stage 5a: the main supervisor's queue carries them as decidable ---
    _login(client, main)
    main_queue = {item["submission_id"]: item for item in client.get("/api/review-queue").json()["items"]}
    for entry in routed:
        item = main_queue[entry["submission"]["id"]]
        assert item["viewer_role"] == "main"

    # --- Stage 5b: the co-supervisor sees the same cases, as advisory ---
    _login(client, co)
    co_queue = {item["submission_id"]: item for item in client.get("/api/review-queue").json()["items"]}
    for entry in routed:
        item = co_queue[entry["submission"]["id"]]
        assert item["viewer_role"] == "co"
        # Same item id: the difference between them is authority, not visibility.
        assert item["id"] == main_queue[entry["submission"]["id"]]["id"]

    first_item_id = main_queue[routed[0]["submission"]["id"]]["id"]

    # The adviser contributes in writing, and cannot decide.
    assert client.post(
        f"/api/review-queue/{first_item_id}/comments",
        json={"body": "Reference 1 looks thin to me."},
    ).status_code == 201
    assert client.post(
        f"/api/review-queue/{first_item_id}/decision",
        json={"decision_type": "approve"},
    ).status_code == 403

    # --- Stage 5c: the main supervisor reads the advice beside the evidence ---
    _login(client, main)
    detail = client.get(f"/api/review-queue/{first_item_id}").json()
    assert [c["author_role"] for c in detail["comments"]] == ["co"]
    assert detail["comments"][0]["body"] == "Reference 1 looks thin to me."

    decision = client.post(
        f"/api/review-queue/{first_item_id}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "Confirm the first reference before resubmitting.",
        },
    )
    assert decision.status_code == 201

    # --- Stage 6: the student revises, and the revision stays a version ---
    _login(client, student)
    revised_id = routed[0]["submission"]["id"]
    feedback = client.get(f"/api/students/{student_user['id']}/feedback")
    assert feedback.status_code == 200

    second_version = client.post(
        f"/api/submissions/{revised_id}/versions",
        files={
            "file": (
                "draft-v2.docx",
                _docx(
                    [
                        "A claim (Smith, 2021).",
                        "References",
                        "Smith, J. (2021). A paper. https://doi.org/10.1000/real",
                    ]
                ),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert second_version.status_code == 200, second_version.text

    after = client.get(f"/api/submissions/{revised_id}").json()
    assert len(after["versions"]) == 2

    # The whole point: revising did not create a third submission, and the first
    # version and its analysis are still there.
    listed_again = client.get(f"/api/students/{student_user['id']}/submissions").json()
    assert len(listed_again["items"]) == 2

    # --- The supervisor's own record reflects one decision, by one person ---
    _login(client, main)
    decided = client.get(f"/api/review-queue/{first_item_id}").json()
    assert len(decided["decisions"]) == 1
    assert decided["decisions"][0]["supervisor_id"] == main_user["id"]
    assert decided["decisions"][0]["decision_type"] == "revision_required"
