import os
from collections.abc import Iterator
from io import BytesIO
from uuid import uuid4

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.connection import get_connection
from app.services.auth import hash_password
from app.main import create_app
from app.services.references.crossref import CrossrefLookup, CrossrefWork

# Integration tests need a real PostgreSQL. TEST_DATABASE_URL overrides the
# local default so CI can point at its own server.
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
                  claim_evidence_results,
                  claims,
                  claim_analysis_runs,
                  learning_policy_applications,
                  audit_events,
                  student_supervisor_assignments,
                  student_feedback,
                  expert_decisions,
                  review_queue_items,
                  risk_assessments,
                  rubric_scores,
                  reference_verifications,
                  reference_crawler_papers,
                  crossref_lookup_cache,
                  citations,
                  document_references,
                  parsed_documents,
                  thesis_versions,
                  submissions,
                  users
                RESTART IDENTITY CASCADE
                """
            )
        _sign_in_student(test_client)
        yield test_client

    settings.database_url = original_database_url
    settings.upload_dir = original_upload_dir


# ---------------------------------------------------------------------------
# Authentication helpers
# ---------------------------------------------------------------------------
#
# Every data route now requires a signed-in principal and checks that the
# principal owns - or is assigned to - the record. These helpers give a test a
# real session rather than bypassing the check, so the tests exercise the same
# path a browser does.


def _sign_in(client: TestClient, *, role: str, name: str, email: str) -> dict:
    """Create a user with a known password and log the client in as them."""
    username = f"{role}-{uuid4().hex[:10]}"
    password = "Test@12345"
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (email) DO UPDATE
              SET username = EXCLUDED.username,
                  password_hash = EXCLUDED.password_hash
            RETURNING id
            """,
            (str(uuid4()), username, name, email, role, hash_password(password)),
        )
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["user"]


def _sign_in_as_existing(client: TestClient, username: str) -> dict:
    """Sign in as a user the test already created, by setting a known password."""
    password = "Test@12345"
    for connection in get_connection():
        connection.execute(
            "UPDATE users SET password_hash = %s WHERE username = %s",
            (hash_password(password), username),
        )
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["user"]


def _sign_in_student(client: TestClient, email: str = "aina@example.com") -> dict:
    return _sign_in(client, role="student", name="Aina Student", email=email)


def _sign_in_supervisor(client: TestClient, email: str = "review@example.com") -> dict:
    """Sign in as the supervisor with this email.

    Upserting on email means this reuses the supervisor row create_submission
    already made, so the student assignment that grants access survives.
    """
    return _sign_in(client, role="supervisor", name="Dr Review", email=email)


def test_create_submission_and_upload_versions(client: TestClient) -> None:
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Detecting Hallucinated References in FYP Drafts",
            "student_name": "Aina Student",
            "student_email": "aina@example.com",
            "programme": "Computer Science",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review@example.com",
        },
    )

    assert create_response.status_code == 201
    submission = create_response.json()
    assert submission["status"] == "draft"
    assert submission["versions"] == []

    first_upload = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "draft-one.docx",
                b"first draft content",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert first_upload.status_code == 200
    uploaded = first_upload.json()
    assert uploaded["status"] == "uploaded"
    assert uploaded["versions"][0]["version_number"] == 1
    assert uploaded["versions"][0]["original_filename"] == "draft-one.docx"
    assert uploaded["versions"][0]["file_size_bytes"] == len(b"first draft content")
    assert uploaded["versions"][0]["markdown_status"] == "failed"

    second_upload = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("draft-two.docx", b"second draft content", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )

    assert second_upload.status_code == 200
    latest = second_upload.json()
    assert len(latest["versions"]) == 2
    assert latest["versions"][0]["version_number"] == 1
    assert latest["versions"][1]["version_number"] == 2
    assert latest["current_version_id"] == latest["versions"][1]["id"]

    detail_response = client.get(f"/api/submissions/{submission['id']}")
    assert detail_response.status_code == 200
    assert len(detail_response.json()["versions"]) == 2

    for connection in get_connection():
        upload_events = connection.execute(
            """
            SELECT entity_id, details_json
            FROM audit_events
            WHERE entity_type = 'thesis_version' AND action = 'uploaded'
              AND details_json->>'submission_id' = %s
            ORDER BY created_at
            """,
            (submission["id"],),
        ).fetchall()
        assert len(upload_events) == 2
        assert [event["details_json"]["version_number"] for event in upload_events] == [1, 2]
        assert upload_events[1]["entity_id"] == latest["versions"][1]["id"]

    student_list_response = client.get(
        f"/api/students/{submission['student_id']}/submissions",
    )
    assert student_list_response.status_code == 200
    assert student_list_response.json()["items"][0]["id"] == submission["id"]

    # The supervisor's own list is readable by that supervisor, not by the student.
    assert client.get(f"/api/supervisors/{submission['supervisor_id']}/submissions").status_code == 404

    _sign_in_supervisor(client, email="review@example.com")
    supervisor_list_response = client.get(
        f"/api/supervisors/{submission['supervisor_id']}/submissions",
    )
    assert supervisor_list_response.status_code == 200
    assert supervisor_list_response.json()["items"][0]["id"] == submission["id"]


def test_upload_rejects_empty_and_unsupported_files_without_creating_versions(
    client: TestClient,
) -> None:
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Upload Validation Test",
            "student_name": "Aina Student",
            "student_email": "aina-upload-validation@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-upload-validation@example.com",
        },
    )
    submission = create_response.json()

    empty_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("empty.docx", b"", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    unsupported_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("notes.exe", b"not a thesis", "application/octet-stream")},
    )

    assert empty_response.status_code == 422
    assert empty_response.json()["detail"] == "Thesis draft cannot be empty."
    assert unsupported_response.status_code == 422
    assert "Unsupported thesis file type" in unsupported_response.json()["detail"]

    detail = client.get(f"/api/submissions/{submission['id']}").json()
    assert detail["status"] == "draft"
    assert detail["current_version_id"] is None
    assert detail["versions"] == []


def test_upload_docx_creates_markdown_review_copy(client: TestClient) -> None:
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Markdown Conversion Test",
            "student_name": "Aina Student",
            "student_email": "aina-md@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-md@example.com",
        },
    )
    submission = create_response.json()
    document_bytes = _build_sample_docx(
        [
            "Chapter 1 Introduction",
            "This thesis checks whether uploads become Markdown review copies.",
            "References",
            "Smith, J. (2021). Markdown review copies. Journal of Auditable Systems.",
        ]
    )

    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "markdown-source.docx",
                document_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert upload_response.status_code == 200
    version = upload_response.json()["versions"][0]
    assert version["markdown_status"] == "converted"
    assert version["markdown_engine"] == "python-docx"
    assert version["markdown_path"].endswith(".md")

    markdown_response = client.get(
        f"/api/submissions/{submission['id']}/versions/{version['id']}/markdown",
    )

    assert markdown_response.status_code == 200
    assert "# markdown-source.docx" in markdown_response.text
    assert "This thesis checks whether uploads become Markdown review copies." in markdown_response.text


def test_upload_text_creates_markdown_review_copy(client: TestClient) -> None:
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Text Markdown Conversion Test",
            "student_name": "Aina Student",
            "student_email": "aina-text-md@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-text-md@example.com",
        },
    )
    submission = create_response.json()

    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("draft.txt", b"Plain text thesis draft.", "text/plain")},
    )

    assert upload_response.status_code == 200
    version = upload_response.json()["versions"][0]
    assert version["markdown_status"] == "converted"
    assert version["markdown_engine"] == "text"

    markdown_response = client.get(
        f"/api/submissions/{submission['id']}/versions/{version['id']}/markdown",
    )

    assert markdown_response.status_code == 200
    assert "Plain text thesis draft." in markdown_response.text


def test_markdown_conversion_endpoint_regenerates_pending_copy(client: TestClient) -> None:
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Markdown Regeneration Test",
            "student_name": "Aina Student",
            "student_email": "aina-md-regen@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-md-regen@example.com",
        },
    )
    submission = create_response.json()
    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("draft.txt", b"Regenerate me.", "text/plain")},
    )
    version = upload_response.json()["versions"][0]

    for connection in get_connection():
        connection.execute(
            """
            UPDATE thesis_versions
            SET markdown_path = NULL,
                markdown_status = 'pending',
                markdown_error = NULL
            WHERE id = %s
            """,
            (version["id"],),
        )

    conversion_response = client.post(
        f"/api/submissions/{submission['id']}/versions/{version['id']}/markdown",
    )

    assert conversion_response.status_code == 200
    regenerated = conversion_response.json()["versions"][0]
    assert regenerated["markdown_status"] == "converted"

    markdown_response = client.get(
        f"/api/submissions/{submission['id']}/versions/{version['id']}/markdown",
    )
    assert markdown_response.status_code == 200
    assert "Regenerate me." in markdown_response.text


def test_create_submission_requires_assigned_supervisor(client: TestClient) -> None:
    response = client.post(
        "/api/submissions",
        json={
            "title": "Missing Supervisor Test",
            "student_name": "Aina Student",
            "student_email": "aina-no-supervisor@example.com",
        },
    )

    assert response.status_code == 422
    assert "main supervisor" in response.json()["detail"]


def test_admin_can_assign_student_to_supervisor(client: TestClient) -> None:
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES
              ('assign-student-user', 'assign-student', 'Assign Student', 'assign-student@example.com', 'student', 'disabled'),
              ('assign-supervisor-user', 'assign-supervisor', 'Assign Supervisor', 'assign-supervisor@example.com', 'supervisor', 'disabled'),
              ('assign-admin-user', 'assign-admin', 'Assign Admin', 'assign-admin@example.com', 'admin', 'disabled')
            """
        )

    # Assigning a supervisor is an administrator's action.
    _sign_in_as_existing(client, "assign-admin")
    assignment_response = client.post(
        "/api/admin/student-supervisor-assignments",
        json={
            "student_username": "assign-student",
            "supervisor_username": "assign-supervisor",
            "assigned_by_username": "assign-admin",
        },
    )

    assert assignment_response.status_code == 201
    assignment = assignment_response.json()
    assert assignment["student_username"] == "assign-student"
    assert assignment["supervisor_username"] == "assign-supervisor"

    # A student reads their own assignment.
    _sign_in_as_existing(client, "assign-student")
    supervisors_response = client.get(
        "/api/students/assign-student-user/supervisors",
    )

    assert supervisors_response.status_code == 200
    supervisors = supervisors_response.json()["supervisors"]
    assert len(supervisors) == 1
    assert supervisors[0]["supervisor_username"] == "assign-supervisor"
    assert supervisors[0]["supervisor_email"] == "assign-supervisor@example.com"

    submission_response = client.post(
        "/api/submissions",
        json={
            "title": "Assigned Student Submission",
            "student_name": "Assign Student",
            "student_email": "assign-student@example.com",
        },
    )

    assert submission_response.status_code == 201
    submission = submission_response.json()
    assert submission["supervisor_id"] == "assign-supervisor-user"


def test_submission_rewrites_reserved_demo_email_domains(client: TestClient) -> None:
    response = client.post(
        "/api/submissions",
        json={
            "title": "Reserved Demo Domain Compatibility",
            "student_name": "Demo Student",
            "student_email": "student@verilearn.test",
            "supervisor_name": "Demo Supervisor",
            "supervisor_email": "supervisor@verilearn.test",
        },
    )

    assert response.status_code == 201
    submission = response.json()
    assert submission["supervisor_email"] == "supervisor@verilearn.edu.my"
    # The student is whoever is signed in. A reserved demo address in the body
    # is display metadata and cannot file the draft under another identity.
    assert submission["student_email"] == "aina@example.com"


def test_login_returns_role_permissions(client: TestClient) -> None:
    for connection in get_connection():
        connection.execute(
            """
            INSERT INTO users (id, username, name, email, role, password_hash)
            VALUES (
              'test-supervisor-user',
              'supervisor',
              'Demo Supervisor',
              'supervisor@verilearn.edu.my',
              'supervisor',
              'pbkdf2_sha256$260000$aGl0bC1zdmYtc3VwZXJ2aXNvci1kZW1vLXNhbHQ=$Xf6AXpFAKRsxOMLF4MLLgWtCXsYMqhdcbYzKMUuB4w4='
            )
            """
        )

    response = client.post(
        "/api/auth/login",
        json={"username": "supervisor", "password": "Supervisor@123"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["user"]["username"] == "supervisor"
    assert payload["user"]["role"] == "supervisor"
    assert payload["landing_page"] == "supervisor"
    assert "review_queue:view" in payload["permissions"]
    assert "review_queue:decide" in payload["permissions"]
    assert "evidence_graph:view" in payload["permissions"]
    assert response.cookies.get("verilearn_session")


def test_knowledge_graph_requires_authenticated_session(client: TestClient) -> None:
    client.cookies.clear()

    response = client.get("/api/submissions/unknown/knowledge-graph")

    assert response.status_code == 401


def test_authenticated_student_can_open_knowledge_graph(client: TestClient) -> None:
    created = client.post(
        "/api/submissions",
        json={
            "title": "Knowledge Graph Test",
            "student_name": "Graph Student",
            "student_email": "graph-student@example.com",
            "supervisor_name": "Graph Supervisor",
            "supervisor_email": "graph-supervisor@example.com",
        },
    ).json()
    document_bytes = _build_sample_docx([
        "Chapter 1",
        "Verified evidence supports this claim (Smith, 2021).",
        "References",
        "Smith, J. (2021). Verified evidence. Review Journal.",
    ])
    client.post(
        f"/api/submissions/{created['id']}/versions",
        files={"file": ("graph.docx", document_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    client.post(f"/api/submissions/{created['id']}/analyze")

    response = client.get(f"/api/submissions/{created['id']}/knowledge-graph")

    assert response.status_code == 200
    payload = response.json()
    assert payload["submission_id"] == created["id"]
    assert payload["node_counts"]["thesis"] == 1
    assert payload["node_counts"]["version"] == 1


def test_login_rejects_wrong_password(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"username": "supervisor", "password": "wrong"},
    )

    assert response.status_code == 401


def test_upload_missing_submission_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/submissions/missing/versions",
        files={"file": ("draft.docx", b"draft", "application/octet-stream")},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Submission not found"


def test_analyze_submission_extracts_docx_citations_and_references(client: TestClient) -> None:
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Citation Extraction Test",
            "student_name": "Aina Student",
            "student_email": "aina-analysis@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-analysis@example.com",
        },
    )
    submission = create_response.json()

    document_bytes = _build_sample_docx(
        [
            "Chapter 2 Literature Review",
            "Reference hallucinations are an emerging academic risk (Smith, 2021).",
            "Rahman (2022) describes supervisor validation as necessary for ambiguous cases.",
            "References",
            "Smith, J. (2021). Detecting hallucinated academic references. Journal of Academic Integrity. https://doi.org/10.1234/example.2021.55",
            "Rahman, A. (2022). Human review in student writing verification. FYP Review Studies.",
        ]
    )
    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "sample-thesis.docx",
                document_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload_response.status_code == 200

    analyze_response = client.post(f"/api/submissions/{submission['id']}/analyze")

    assert analyze_response.status_code == 200
    analysis = analyze_response.json()
    assert analysis["source_format"] == "docx"
    assert analysis["status"] == "parsed"
    assert analysis["citation_count"] == 2
    assert analysis["reference_count"] == 2
    assert analysis["citations"][0]["raw_text"] == "(Smith, 2021)"
    assert analysis["citations"][1]["raw_text"] == "Rahman (2022)"
    assert analysis["references"][0]["doi"] == "10.1234/example.2021.55"
    assert analysis["references"][0]["publication_year"] == 2021

    list_response = client.get(f"/api/submissions/{submission['id']}/analysis")
    assert list_response.status_code == 200
    listed = list_response.json()
    assert listed["submission_id"] == submission["id"]
    assert len(listed["analyses"]) == 1


def test_analyze_plain_text_draft_extracts_references(client: TestClient) -> None:
    """Every format the upload accepts must reach real extraction.

    A .txt or .md draft is converted to a Markdown review copy on upload and
    parsed from there. Before this, non-DOCX uploads were accepted and then
    recorded as unsupported, so a student could submit a draft that was never
    actually checked.
    """
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Plain Text Parser Test",
            "student_name": "Aina Student",
            "student_email": "aina-plaintext@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-plaintext@example.com",
        },
    )
    submission = create_response.json()
    draft = (
        "# Draft\n\n"
        "Attention mechanisms underpin modern language models (Vaswani et al., 2017).\n\n"
        "## References\n\n"
        "Vaswani, A., & Shazeer, N. (2017). Attention is all you need. NeurIPS. "
        "https://doi.org/10.48550/arXiv.1706.03762\n"
    )
    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("draft.txt", draft.encode(), "text/plain")},
    )
    assert upload_response.status_code == 200

    analyze_response = client.post(f"/api/submissions/{submission['id']}/analyze")

    assert analyze_response.status_code == 200
    analysis = analyze_response.json()
    assert analysis["status"] in {"parsed", "needs_review"}
    assert analysis["source_format"] == "txt"
    assert analysis["citation_count"] >= 1
    assert analysis["reference_count"] == 1
    assert analysis["references"][0]["doi"] == "10.48550/arXiv.1706.03762"


def test_analyze_records_uncertainty_when_conversion_failed(client: TestClient) -> None:
    """A file that could not be read must not look like a file with nothing wrong."""
    create_response = client.post(
        "/api/submissions",
        json={
            "title": "Unconvertible Draft Test",
            "student_name": "Aina Student",
            "student_email": "aina-unconvertible@example.com",
            "supervisor_name": "Dr Review",
            "supervisor_email": "review-unconvertible@example.com",
        },
    )
    submission = create_response.json()
    # Not a real PDF, so Markdown conversion fails - the same state a genuine
    # PDF reaches on a host without the optional Docling extra installed.
    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={"file": ("draft.pdf", b"not really a pdf", "application/pdf")},
    )
    assert upload_response.status_code == 200
    assert upload_response.json()["versions"][0]["markdown_status"] != "converted"

    analyze_response = client.post(f"/api/submissions/{submission['id']}/analyze")

    assert analyze_response.status_code == 200
    analysis = analyze_response.json()
    assert analysis["status"] == "failed"
    assert "markdown_conversion_unavailable" in analysis["uncertainty_flags"]
    assert analysis["reference_count"] == 0


def test_verify_references_matches_crossref_metadata(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(client)

    verify_response = client.post(f"/api/submissions/{submission_id}/verify-references")

    assert verify_response.status_code == 200
    verification_batch = verify_response.json()
    assert verification_batch["submission_id"] == submission_id
    assert len(verification_batch["verifications"]) == 2
    assert verification_batch["verifications"][0]["status"] == "verified"
    assert verification_batch["verifications"][0]["matched_doi"] == "10.1234/example.2021.55"
    assert verification_batch["verifications"][0]["confidence"] >= 0.82
    evidence = verification_batch["verifications"][0]["evidence_json"]
    assert evidence["module"] == "reference_verification"
    assert evidence["source"] == "crossref"
    assert evidence["match_features"]["doi_match"] is True
    assert verification_batch["verifications"][1]["status"] in {"verified", "uncertain"}

    analysis_response = client.get(f"/api/submissions/{submission_id}/analysis")
    assert analysis_response.status_code == 200
    latest = analysis_response.json()["analyses"][0]
    assert latest["references"][0]["latest_verification"]["status"] == "verified"
    assert latest["references"][0]["latest_verification"]["evidence_json"]["source"] == "crossref"


def test_reference_verification_uses_crossref_cache(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(client)

    first_response = client.post(f"/api/submissions/{submission_id}/verify-references")
    second_response = client.post(f"/api/submissions/{submission_id}/verify-references")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert fake_client.doi_calls == 1
    assert fake_client.bibliographic_calls == 1
    assert len(second_response.json()["verifications"]) == 2


def test_claim_analysis_aligns_verified_evidence_and_preserves_runs(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(client)
    assert client.post(f"/api/submissions/{submission_id}/verify-references").status_code == 200

    first_response = client.post(f"/api/submissions/{submission_id}/analyze-claims")
    second_response = client.post(f"/api/submissions/{submission_id}/analyze-claims")

    assert first_response.status_code == 200
    first = first_response.json()
    assert first["analyzer_name"] == "local-claim-evidence-analyzer"
    assert first["claim_count"] >= 2
    assert first["claims"][0]["evidence"][0]["citation_id"] is not None
    assert all(
        claim["evidence"][0]["support_status"] != "supported"
        for claim in first["claims"]
    )
    assert any(
        "no_ingested_paper_evidence" in claim["evidence"][0]["uncertainty_flags"]
        for claim in first["claims"]
    )
    assert second_response.status_code == 200
    assert second_response.json()["id"] != first["id"]

    list_response = client.get(f"/api/submissions/{submission_id}/claims")
    assert list_response.status_code == 200
    assert len(list_response.json()["analyses"]) == 2

    for connection in get_connection():
        audit = connection.execute(
            "SELECT details_json FROM audit_events WHERE entity_id = %s AND action = 'claims_analyzed'",
            (first["id"],),
        ).fetchone()
        assert audit["details_json"]["submission_id"] == submission_id


def test_score_low_risk_verified_references_auto_approves(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(client, include_second_doi=True)
    verify_response = client.post(f"/api/submissions/{submission_id}/verify-references")
    assert verify_response.status_code == 200

    score_response = client.post(f"/api/submissions/{submission_id}/score")

    assert score_response.status_code == 200
    result = score_response.json()
    assert result["rubric_score"]["total_score"] >= 15
    assert result["risk_assessment"]["risk_level"] == "low"
    assert result["risk_assessment"]["routing_decision"] == "auto_approved"
    assert result["review_queue_item"] is None

    for connection in get_connection():
        policy = connection.execute(
            """
            SELECT policy_version, decision_sample_count, original_priority, applied_priority
            FROM learning_policy_applications
            WHERE risk_assessment_id = %s
            """,
            (result["risk_assessment"]["id"],),
        ).fetchone()
        assert policy == {
            "policy_version": "priority-v1",
            "decision_sample_count": 0,
            "original_priority": "normal",
            "applied_priority": "normal",
        }

    detail_response = client.get(f"/api/submissions/{submission_id}")
    assert detail_response.json()["status"] == "approved"


def test_score_medium_risk_routes_to_review(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(client)
    verify_response = client.post(f"/api/submissions/{submission_id}/verify-references")
    assert verify_response.status_code == 200
    _mark_one_reference_not_found(submission_id)

    score_response = client.post(f"/api/submissions/{submission_id}/score")

    assert score_response.status_code == 200
    result = score_response.json()
    assert result["risk_assessment"]["risk_level"] == "medium"
    assert result["risk_assessment"]["routing_decision"] == "human_review_required"
    assert result["review_queue_item"]["status"] == "pending"
    assert result["review_queue_item"]["priority"] == "normal"
    assert "crossref_not_found" in result["risk_assessment"]["uncertainty_flags"]

    detail_response = client.get(f"/api/submissions/{submission_id}")
    assert detail_response.json()["status"] == "review_required"


def test_score_high_risk_routes_to_priority_review(client: TestClient) -> None:
    submission_id = _create_analyzed_submission(client)
    _mark_references_not_found(submission_id)

    score_response = client.post(f"/api/submissions/{submission_id}/score")

    assert score_response.status_code == 200
    result = score_response.json()
    assert result["rubric_score"]["total_score"] <= 8
    assert result["risk_assessment"]["risk_level"] == "high"
    assert result["risk_assessment"]["routing_decision"] == "human_review_required"
    assert result["review_queue_item"]["priority"] == "high"

    # Re-parsing the same version must not briefly make a routed case look clean.
    assert client.post(f"/api/submissions/{submission_id}/analyze").status_code == 200
    assert client.get(f"/api/submissions/{submission_id}").json()["status"] == "review_required"


def test_review_queue_lists_and_shows_flagged_evidence(client: TestClient) -> None:
    submission_id = _create_review_required_submission(client)

    # The student who owns the draft cannot read the supervisor's queue.
    assert client.get("/api/review-queue").status_code == 403

    _sign_in_supervisor(client, email="review-reference@example.com")
    queue_response = client.get("/api/review-queue")

    assert queue_response.status_code == 200
    items = queue_response.json()["items"]
    assert len(items) == 1
    assert items[0]["submission_id"] == submission_id
    assert items[0]["risk_level"] == "high"
    assert items[0]["priority"] == "high"

    detail_response = client.get(f"/api/review-queue/{items[0]['id']}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["item"]["id"] == items[0]["id"]
    assert detail["rubric_score"]["total_score"] <= 8
    assert detail["risk_assessment"]["risk_level"] == "high"
    assert detail["parsed_document"]["references"][0]["latest_verification"]["status"] == "not_found"


def test_review_decision_requires_comments_for_revision(client: TestClient) -> None:
    _create_review_required_submission(client)
    queue_item_id = _open_queue_as_supervisor(client)[0]["id"]

    response = client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={"decision_type": "revision_required"},
    )

    assert response.status_code == 422

    whitespace_response = client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={"decision_type": "reject", "comments": "   \n  "},
    )
    assert whitespace_response.status_code == 422


def test_review_decision_persists_and_audits(client: TestClient) -> None:
    submission_id = _create_review_required_submission(client)
    queue_item_id = _open_queue_as_supervisor(client)[0]["id"]

    decision_response = client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "The cited works could not be verified. Please revise the bibliography.",
            "supervisor_name": "Dr Review",
            "supervisor_email": "reviewer@example.com",
        },
    )

    assert decision_response.status_code == 201
    decision = decision_response.json()
    assert decision["decision_type"] == "revision_required"
    assert decision["comments"].startswith("The cited works")

    duplicate_response = client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={"decision_type": "approve", "comments": "Changed my mind"},
    )
    assert duplicate_response.status_code == 409

    queue_response = client.get("/api/review-queue")
    assert queue_response.json()["items"] == []

    detail_response = client.get(f"/api/review-queue/{queue_item_id}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["item"]["status"] == "decided"
    assert detail["decisions"][0]["decision_type"] == "revision_required"

    submission_response = client.get(f"/api/submissions/{submission_id}")
    assert submission_response.json()["status"] == "revision_required"
    assert client.post(f"/api/submissions/{submission_id}/analyze").status_code == 200
    assert client.get(f"/api/submissions/{submission_id}").json()["status"] == "revision_required"

    for connection in get_connection():
        # Select the event by name, not by "the most recent one". Recording a
        # decision writes several events inside one transaction, so they share a
        # created_at to the microsecond and ORDER BY created_at cannot separate
        # them - the same tie that let the wrong verification row reach students.
        audit = connection.execute(
            """
            SELECT action, details_json, actor_user_id
            FROM audit_events
            WHERE entity_type = 'expert_decision' AND action = 'expert_decision_recorded'
            """,
        ).fetchone()
        assert audit is not None
        assert audit["details_json"]["decision_type"] == "revision_required"
        # The decision is attributed to the supervisor who signed in, not to
        # whatever the request body claimed.
        assert audit["actor_user_id"] is not None


def test_student_feedback_returns_specific_constructive_guidance(client: TestClient) -> None:
    submission_id = _create_review_required_submission(client)
    submission = client.get(f"/api/submissions/{submission_id}").json()
    queue_item_id = _open_queue_as_supervisor(client)[0]["id"]

    decision_response = client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "Please verify the references and upload a corrected bibliography.",
            "supervisor_name": "Dr Review",
            "supervisor_email": "reviewer-feedback@example.com",
        },
    )
    assert decision_response.status_code == 201

    feedback_response = client.get(f"/api/students/{submission['student_id']}/feedback")

    assert feedback_response.status_code == 200
    payload = feedback_response.json()
    assert payload["student_id"] == submission["student_id"]
    assert len(payload["feedback"]) == 1
    feedback = payload["feedback"][0]
    assert feedback["submission_id"] == submission_id
    assert feedback["decision_status"] == "revision_required"
    assert "Automated checks are used to support review" in feedback["summary"]
    assert "do not replace academic judgement" in feedback["summary"]
    assert feedback["issues"][0]["citation_or_reference"].startswith("Smith, J.")
    assert "Crossref" in feedback["issues"][0]["issue"]
    assert any("Upload a revised thesis version" in suggestion for suggestion in feedback["revision_suggestions"])


def test_student_feedback_missing_student_returns_404(client: TestClient) -> None:
    response = client.get("/api/students/missing/feedback")

    assert response.status_code == 404
    assert response.json()["detail"] == "Student not found"


def test_supervisor_dashboard_aggregates_review_and_decision_data(client: TestClient) -> None:
    decided_submission_id = _create_review_required_submission(
        client,
        student_email="dashboard-one@example.com",
        supervisor_email="dashboard-supervisor@example.com",
    )
    pending_submission_id = _create_review_required_submission(
        client,
        student_email="dashboard-two@example.com",
        supervisor_email="dashboard-supervisor@example.com",
    )
    decided_submission = client.get(f"/api/submissions/{decided_submission_id}").json()
    queue_items = _open_queue_as_supervisor(client, supervisor_email="dashboard-supervisor@example.com")
    queue_item_id = next(
        item["id"] for item in queue_items if item["submission_id"] == decided_submission_id
    )

    decision_response = client.post(
        f"/api/review-queue/{queue_item_id}/decision",
        json={
            "decision_type": "revision_required",
            "comments": "Repeated reference verification issues need correction.",
            "supervisor_name": "Dashboard Supervisor",
            "supervisor_email": "dashboard-supervisor@example.com",
        },
    )
    assert decision_response.status_code == 201

    dashboard_response = client.get(
        f"/api/supervisors/{decided_submission['supervisor_id']}/dashboard"
    )

    assert dashboard_response.status_code == 200
    dashboard = dashboard_response.json()
    assert dashboard["supervisor_id"] == decided_submission["supervisor_id"]
    assert dashboard["assigned_submission_count"] == 2
    assert dashboard["pending_review_count"] == 1
    assert dashboard["completed_decision_count"] == 1
    assert dashboard["risk_trends"][0]["label"] == "high"
    assert dashboard["risk_trends"][0]["count"] == 2
    assert dashboard["decision_outcomes"][0]["label"] == "revision_required"
    assert dashboard["confidence_by_decision"][0]["decision_type"] == "revision_required"
    assert dashboard["common_issues"][0]["issue"].startswith("The reference could not be matched")
    assert dashboard["expert_feedback_dataset"][0]["submission_id"] == decided_submission_id
    assert dashboard["expert_feedback_dataset"][0]["decision_type"] == "revision_required"
    assert "student_name" not in dashboard["expert_feedback_dataset"][0]

    pending_detail = client.get(f"/api/submissions/{pending_submission_id}").json()
    assert pending_detail["status"] == "review_required"


def test_supervisor_dashboard_missing_supervisor_returns_404(client: TestClient) -> None:
    response = client.get("/api/supervisors/missing/dashboard")

    assert response.status_code == 404
    assert response.json()["detail"] == "Supervisor not found"


def _build_sample_docx(paragraphs: list[str]) -> bytes:
    document = Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _create_analyzed_submission(
    client: TestClient,
    *,
    include_second_doi: bool = False,
    student_email: str = "aina-reference@example.com",
    supervisor_email: str | None = "review-reference@example.com",
) -> str:
    payload = {
        "title": "Reference Verification Test",
        "student_name": "Aina Student",
        "student_email": student_email,
    }
    if supervisor_email:
        payload["supervisor_name"] = "Dashboard Supervisor"
        payload["supervisor_email"] = supervisor_email
    create_response = client.post(
        "/api/submissions",
        json=payload,
    )
    submission = create_response.json()
    document_bytes = _build_sample_docx(
        [
            "Reference hallucinations are an emerging academic risk (Smith, 2021).",
            "Rahman (2022) describes supervisor validation as necessary for ambiguous cases.",
            "References",
            "Smith, J. (2021). Detecting hallucinated academic references. Journal of Academic Integrity. https://doi.org/10.1234/example.2021.55",
            (
                "Rahman, A. (2022). Human review in student writing verification. FYP Review Studies. https://doi.org/10.5678/review.2022.1"
                if include_second_doi
                else "Rahman, A. (2022). Human review in student writing verification. FYP Review Studies."
            ),
        ]
    )
    upload_response = client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "verification-sample.docx",
                document_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload_response.status_code == 200
    analyze_response = client.post(f"/api/submissions/{submission['id']}/analyze")
    assert analyze_response.status_code == 200
    return submission["id"]



def _open_queue_as_supervisor(
    client: TestClient,
    *,
    supervisor_email: str = "review-reference@example.com",
) -> list[dict]:
    """Switch to the supervisor's session and return their review queue.

    The queue is scoped to the signed-in supervisor now, so reaching it as the
    student - which is what these tests used to do implicitly - is a 403.
    """
    _sign_in_supervisor(client, email=supervisor_email)
    response = client.get("/api/review-queue")
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _create_review_required_submission(
    client: TestClient,
    *,
    student_email: str = "aina-reference@example.com",
    supervisor_email: str | None = "review-reference@example.com",
) -> str:
    submission_id = _create_analyzed_submission(
        client,
        student_email=student_email,
        supervisor_email=supervisor_email,
    )
    _mark_references_not_found(submission_id)
    score_response = client.post(f"/api/submissions/{submission_id}/score")
    assert score_response.status_code == 200
    assert score_response.json()["review_queue_item"] is not None
    return submission_id


def _install_fake_crossref(monkeypatch: pytest.MonkeyPatch) -> "_FakeCrossrefClient":
    fake_client = _FakeCrossrefClient()
    monkeypatch.setattr(
        "app.services.references.verification.CrossrefClient",
        lambda: fake_client,
    )
    return fake_client

class _FakeCrossrefClient:
    def __init__(self) -> None:
        self.doi_calls = 0
        self.bibliographic_calls = 0
        self.search_calls = 0
        self.list_calls = 0
        self.last_search_offset = 0

    def lookup_by_doi(self, doi: str) -> CrossrefLookup:
        self.doi_calls += 1
        if "10.5678/review.2022.1" in doi:
            raw = {
                "DOI": "10.5678/review.2022.1",
                "title": ["Human review in student writing verification"],
                "author": [{"family": "Rahman", "given": "A."}],
                "container-title": ["FYP Review Studies"],
                "published": {"date-parts": [[2022]]},
                "type": "journal-article",
            }
            return CrossrefLookup(
                lookup_key="doi:10.5678/review.2022.1",
                lookup_type="doi",
                request_url=f"https://api.crossref.org/works/{doi}",
                status_code=200,
                response_json={"message": raw},
                error_message=None,
                work=CrossrefWork(
                    doi="10.5678/review.2022.1",
                    title="Human review in student writing verification",
                    authors_text="Rahman, A.",
                    publication_year=2022,
                    venue="FYP Review Studies",
                    raw=raw,
                ),
            )
        raw = {
            "DOI": "10.1234/example.2021.55",
            "title": ["Detecting hallucinated academic references"],
            "author": [{"family": "Smith", "given": "J."}],
            "container-title": ["Journal of Academic Integrity"],
            "published": {"date-parts": [[2021]]},
            "type": "journal-article",
            "link": [
                {
                    "URL": "https://example.com/open-paper.pdf",
                    "content-type": "application/pdf",
                }
            ],
        }
        return CrossrefLookup(
            lookup_key="doi:10.1234/example.2021.55",
            lookup_type="doi",
            request_url=f"https://api.crossref.org/works/{doi}",
            status_code=200,
            response_json={"message": raw},
            error_message=None,
            work=CrossrefWork(
                doi="10.1234/example.2021.55",
                title="Detecting hallucinated academic references",
                authors_text="Smith, J.",
                publication_year=2021,
                venue="Journal of Academic Integrity",
                raw=raw,
            ),
        )

    def lookup_by_bibliographic_text(self, text: str) -> CrossrefLookup:
        self.bibliographic_calls += 1
        compact = " ".join(text.split())
        return CrossrefLookup(
            lookup_key=f"bibliographic:{compact.lower()}",
            lookup_type="bibliographic",
            request_url="https://api.crossref.org/works?query.bibliographic=Rahman",
            status_code=200,
            response_json={
                "message": {
                    "items": [
                        {
                            "DOI": "10.5678/review.2022.1",
                            "title": ["Human review in student writing verification"],
                            "author": [{"family": "Rahman", "given": "A."}],
                            "container-title": ["FYP Review Studies"],
                            "published": {"date-parts": [[2022]]},
                        }
                    ]
                }
            },
            error_message=None,
            work=CrossrefWork(
                doi="10.5678/review.2022.1",
                title="Human review in student writing verification",
                authors_text="Rahman, A.",
                publication_year=2022,
                venue="FYP Review Studies",
                raw={},
            ),
        )

    def search_works(self, query: str, *, limit: int = 5, offset: int = 0) -> CrossrefLookup:
        self.search_calls += 1
        compact = " ".join(query.split())
        if "thesis" in compact.lower():
            items = [
                {
                    "DOI": "10.9999/verilearn.thesis.2026",
                    "title": ["Human-in-the-loop student verification thesis"],
                    "author": [{"family": "Aina", "given": "Student"}],
                    "container-title": ["Institutional Repository"],
                    "published": {"date-parts": [[2026]]},
                    "type": "dissertation",
                }
            ]
        elif "pagination" in compact.lower():
            items = [
                {
                    "DOI": f"10.1234/pagination.{offset + index}",
                    "title": [f"Pagination test paper {offset + index}"],
                    "author": [{"family": "Smith", "given": "J."}],
                    "container-title": ["Journal of Academic Integrity"],
                    "published": {"date-parts": [[2021]]},
                    "type": "journal-article",
                }
                for index in range(limit)
            ]
        else:
            items = [
                {
                    "DOI": "10.1234/example.2021.55",
                    "title": ["Detecting hallucinated academic references"],
                    "author": [{"family": "Smith", "given": "J."}],
                    "container-title": ["Journal of Academic Integrity"],
                    "published": {"date-parts": [[2021]]},
                    "type": "journal-article",
                    "link": [
                        {
                            "URL": "https://example.com/open-paper.pdf",
                            "content-type": "application/pdf",
                        }
                    ],
                }
            ]
        self.last_search_offset = offset
        return CrossrefLookup(
            lookup_key=f"search:{compact.lower()}:{limit}:{offset}",
            lookup_type="search",
            request_url="https://api.crossref.org/works?query=detecting",
            status_code=200,
            response_json={"message": {"items": items}},
            error_message=None,
            work=None,
        )

    def list_works(self, *, limit: int = 10, work_type: str | None = None, offset: int = 0) -> CrossrefLookup:
        self.list_calls += 1
        if work_type == "dissertation":
            items = [
                {
                    "DOI": "10.9999/verilearn.thesis.2026",
                    "title": ["Human-in-the-loop student verification thesis"],
                    "author": [{"family": "Aina", "given": "Student"}],
                    "container-title": ["Institutional Repository"],
                    "published": {"date-parts": [[2026]]},
                    "type": "dissertation",
                }
            ]
        else:
            items = [
                {
                    "DOI": "10.1234/example.2021.55",
                    "title": ["Detecting hallucinated academic references"],
                    "author": [{"family": "Smith", "given": "J."}],
                    "container-title": ["Journal of Academic Integrity"],
                    "published": {"date-parts": [[2021]]},
                    "type": "journal-article",
                    "link": [
                        {
                            "URL": "https://example.com/open-paper.pdf",
                            "content-type": "application/pdf",
                        }
                    ],
                }
            ]
        return CrossrefLookup(
            lookup_key=f"list:{work_type or 'any'}:{limit}:{offset}",
            lookup_type="list",
            request_url="https://api.crossref.org/works?rows=10",
            status_code=200,
            response_json={"message": {"items": items}},
            error_message=None,
            work=None,
        )


def _mark_references_not_found(submission_id: str) -> None:
    for connection in get_connection():
        reference_rows = connection.execute(
            """
            SELECT dr.id, dr.parsed_document_id, dr.thesis_version_id
            FROM document_references dr
            JOIN thesis_versions tv ON tv.id = dr.thesis_version_id
            WHERE tv.submission_id = %s
            """,
            (submission_id,),
        ).fetchall()
        for reference in reference_rows:
            connection.execute(
                """
                INSERT INTO reference_verifications (
                  id,
                  reference_id,
                  parsed_document_id,
                  thesis_version_id,
                  source,
                  status,
                  confidence,
                  match_explanation,
                  uncertainty_flags
                )
                VALUES (
                  %s,
                  %s,
                  %s,
                  %s,
                  'crossref',
                  'not_found',
                  0.0,
                  'No Crossref work matched this reference.',
                  '["crossref_not_found"]'::jsonb
                )
                """,
                (
                    str(uuid4()),
                    reference["id"],
                    reference["parsed_document_id"],
                    reference["thesis_version_id"],
                ),
            )


def _mark_one_reference_not_found(submission_id: str) -> None:
    for connection in get_connection():
        reference = connection.execute(
            """
            SELECT dr.id, dr.parsed_document_id, dr.thesis_version_id
            FROM document_references dr
            JOIN thesis_versions tv ON tv.id = dr.thesis_version_id
            WHERE tv.submission_id = %s
            ORDER BY dr.bibliography_index DESC
            LIMIT 1
            """,
            (submission_id,),
        ).fetchone()
        connection.execute(
            """
            INSERT INTO reference_verifications (
              id,
              reference_id,
              parsed_document_id,
              thesis_version_id,
              source,
              status,
              confidence,
              match_explanation,
              uncertainty_flags
            )
            VALUES (%s, %s, %s, %s, 'crossref', 'not_found', 0.0, %s, %s::jsonb)
            """,
            (
                str(uuid4()),
                reference["id"],
                reference["parsed_document_id"],
                reference["thesis_version_id"],
                "No Crossref work matched this reference.",
                '["crossref_not_found"]',
            ),
        )


# ---------------------------------------------------------------------------
# Scoring idempotency and version scoping
# ---------------------------------------------------------------------------


def test_rescoring_does_not_add_a_second_queue_item(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A supervisor's queue must not refill with duplicates of the same draft.

    Scoring used to insert a new pending review_queue_items row on every call,
    so re-running it - or an unauthenticated caller doing so - silently created
    more review work for a draft already in the queue.
    """
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(
        client,
        student_email="aina-idempotent@example.com",
        supervisor_email="review-idempotent@example.com",
    )
    client.post(f"/api/submissions/{submission_id}/verify-references")

    first = client.post(f"/api/submissions/{submission_id}/score")
    second = client.post(f"/api/submissions/{submission_id}/score")

    assert first.status_code == 200
    assert second.status_code == 200
    first_item = first.json()["review_queue_item"]
    second_item = second.json()["review_queue_item"]
    assert first_item is not None
    # Same queue item, re-pointed at the newer assessment rather than duplicated.
    assert second_item["id"] == first_item["id"]

    queue = _open_queue_as_supervisor(client, supervisor_email="review-idempotent@example.com")
    assert len([item for item in queue if item["submission_id"] == submission_id]) == 1


def test_scoring_refuses_when_the_current_version_is_not_analyzed(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """After a resubmission, scoring must not fall back to the replaced version.

    The old behaviour scored whatever was parsed most recently for the
    submission, so a supervisor could be shown a risk assessment for a draft the
    student had already replaced, labelled as the current standing.
    """
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(
        client,
        student_email="aina-resubmit@example.com",
        supervisor_email="review-resubmit@example.com",
    )
    client.post(f"/api/submissions/{submission_id}/verify-references")
    assert client.post(f"/api/submissions/{submission_id}/score").status_code == 200

    # Resubmit: the new current version has been uploaded but never analysed.
    upload = client.post(
        f"/api/submissions/{submission_id}/versions",
        files={
            "file": (
                "revised.docx",
                _build_sample_docx(["A revised draft with no references yet."]),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 200

    response = client.post(f"/api/submissions/{submission_id}/score")

    assert response.status_code == 409
    assert "has not been analyzed" in response.json()["detail"]


def test_verify_response_carries_the_verification_evidence(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The /verify response must describe the state after verification, not before.

    It used to embed the parsed document as it stood at parse time, so every
    reference came back with a null latest_verification while the stored rows
    said otherwise - and the response's own summary counted them.
    """
    _install_fake_crossref(monkeypatch)
    submission_id = _create_analyzed_submission(
        client,
        student_email="aina-verify-evidence@example.com",
        supervisor_email="review-verify-evidence@example.com",
    )

    response = client.post(f"/api/submissions/{submission_id}/verify")

    assert response.status_code == 200
    references = response.json()["parsed_document"]["references"]
    assert references
    assert all(reference["latest_verification"] is not None for reference in references)

    # And it agrees with what a later read of the stored analysis returns.
    stored = client.get(f"/api/submissions/{submission_id}/analysis").json()
    stored_statuses = {
        reference["id"]: reference["latest_verification"]["status"]
        for reference in stored["analyses"][0]["references"]
    }
    assert {
        reference["id"]: reference["latest_verification"]["status"] for reference in references
    } == stored_statuses


def test_conversion_banner_is_not_parsed_as_the_student_text(client: TestClient) -> None:
    """Every upload gets a Markdown review copy carrying a provenance note.

    That note is machine-authored. Parsed as prose it becomes two well-formed
    sentences, and a supervisor is asked to judge text the system wrote about
    itself - which also inflates the claim counts the rubric reads.
    """
    _sign_in_student(client, "banner@example.com")
    submission = client.post(
        "/api/submissions",
        json={
            "title": "Banner Exclusion",
            "student_name": "Banner Student",
            "student_email": "banner@example.com",
            "supervisor_name": "Banner Supervisor",
            "supervisor_email": "banner-supervisor@example.com",
        },
    ).json()
    client.post(
        f"/api/submissions/{submission['id']}/versions",
        files={
            "file": (
                "draft.md",
                b"# A Title Line With Enough Words\n\n"
                b"Supervision load is unevenly distributed across academic staff (Chen, 2019).\n\n"
                b"References\n\nChen, L. (2019). A paper.\n",
                "text/markdown",
            )
        },
    )
    assert client.post(f"/api/submissions/{submission['id']}/analyze").status_code == 200
    claims = client.post(f"/api/submissions/{submission['id']}/analyze-claims").json()

    texts = [claim["claim_text"] for claim in claims["claims"]]
    assert not any("VERILEARN review" in text for text in texts), texts
    assert not any("readable review copy" in text for text in texts), texts
    # The heading goes too, and the student's own sentence stays.
    assert texts == ["Supervision load is unevenly distributed across academic staff (Chen, 2019)."]
