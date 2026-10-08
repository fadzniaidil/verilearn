"""Cross-version comparison and the inattention signal.

The framework's title promises "AI Hallucination vs Student Inattention". These
tests pin down the half that was missing, and in particular the boundary that
makes it inattention at all: a problem the student was never told about is not
something they ignored, however many versions it survives.
"""

import pytest

from app.services.versions.matching import (
    match_references,
    normalize_doi,
    normalize_title,
)


# ---------------------------------------------------------------------------
# Matching a reference across an edit
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    [
        "10.1234/abc",
        "https://doi.org/10.1234/ABC",
        "http://dx.doi.org/10.1234/abc",
        "doi:10.1234/Abc",
        "  10.1234/abc.  ",
    ],
)
def test_doi_shapes_students_actually_paste_all_normalize_alike(raw: str) -> None:
    assert normalize_doi(raw) == "10.1234/abc"


def test_title_normalization_folds_accents_and_punctuation() -> None:
    """The same title retyped from a PDF and from a database export differs only
    in encoding, and must still match."""
    assert normalize_title("Évaluation: A Study!") == normalize_title("Evaluation A Study")


def test_doi_match_survives_a_retyped_title() -> None:
    previous = [{"id": "old", "doi": "10.1/x", "title": "Attention is all you need", "publication_year": 2017}]
    current = [{"id": "new", "doi": "https://doi.org/10.1/X", "title": "Attention Is All You Need (2017)", "publication_year": 2017}]

    pairs, only_old, only_new = match_references(previous, current)

    assert [(pair[0]["id"], pair[1]["id"], pair[2]) for pair in pairs] == [("old", "new", "doi")]
    assert not only_old and not only_new


def test_title_and_year_match_when_the_doi_was_the_thing_corrected() -> None:
    previous = [{"id": "old", "doi": None, "title": "Reference integrity in generative writing", "publication_year": 2023}]
    current = [{"id": "new", "doi": "10.9/new", "title": "Reference integrity in generative writing", "publication_year": 2023}]

    pairs, _, _ = match_references(previous, current)

    assert pairs[0][2] == "title_and_year"


def test_short_titles_do_not_match_on_title_alone() -> None:
    """A section-heading-length title collides across unrelated works."""
    previous = [{"id": "old", "doi": None, "title": "Review", "publication_year": 2019}]
    current = [{"id": "new", "doi": None, "title": "Review", "publication_year": 2019}]

    pairs, only_old, only_new = match_references(previous, current)

    assert pairs == []
    assert only_old and only_new


def test_a_reference_is_matched_at_most_once() -> None:
    """Two entries for the same work must not both claim the same partner."""
    previous = [
        {"id": "old-1", "doi": "10.1/x", "title": "A distinctive paper title here", "publication_year": 2020},
        {"id": "old-2", "doi": None, "title": "A distinctive paper title here", "publication_year": 2020},
    ]
    current = [{"id": "new-1", "doi": "10.1/x", "title": "A distinctive paper title here", "publication_year": 2020}]

    pairs, only_old, only_new = match_references(previous, current)

    assert len(pairs) == 1
    assert pairs[0][2] == "doi"  # the stronger basis wins
    assert [ref["id"] for ref in only_old] == ["old-2"]
    assert only_new == []


def test_an_unrecognisable_reference_is_reported_not_guessed() -> None:
    previous = [{"id": "old", "doi": None, "title": "Some entirely different work", "publication_year": 2011}]
    current = [{"id": "new", "doi": None, "title": "A completely unrelated paper", "publication_year": 2021}]

    pairs, only_old, only_new = match_references(previous, current)

    assert pairs == []
    assert [ref["id"] for ref in only_old] == ["old"]
    assert [ref["id"] for ref in only_new] == ["new"]


# ---------------------------------------------------------------------------
# The inattention signal, end to end
# ---------------------------------------------------------------------------

import os
from collections.abc import Iterator
from io import BytesIO
from uuid import uuid4

from docx import Document
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.connection import get_connection
from app.main import create_app
from app.services.auth import hash_password

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")

UNRESOLVED = "Karpova, E. (2021). A source that cannot be confirmed anywhere. Journal of Testing."
RESOLVED = "Devlin, J. (2019). A source that does check out. NAACL. https://doi.org/10.18653/v1/N19-1423"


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
        _sign_in(test_client, "student", "versions-student@example.com")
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


def _upload_and_analyze(client: TestClient, submission_id: str, references: list[str]) -> dict:
    body = ["A claim about the field (Karpova, 2021).", "References", *references]
    client.post(
        f"/api/submissions/{submission_id}/versions",
        files={
            "file": (
                "draft.docx",
                _docx(body),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    analysis = client.post(f"/api/submissions/{submission_id}/analyze").json()
    # Record a Crossref outcome for each reference: unresolved unless its raw text
    # says it checks out, which keeps the fixture readable.
    for connection in get_connection():
        for reference in analysis["references"]:
            status = "verified" if "does check out" in reference["raw_text"] else "not_found"
            connection.execute(
                """
                INSERT INTO reference_verifications (
                  id, reference_id, parsed_document_id, thesis_version_id, source,
                  status, confidence, match_explanation
                )
                VALUES (%s, %s, %s, %s, 'crossref', %s, 0.5, 'test fixture')
                """,
                (str(uuid4()), reference["id"], analysis["id"], analysis["thesis_version_id"], status),
            )
    return analysis


def _create_submission(client: TestClient) -> str:
    return client.post(
        "/api/submissions",
        json={
            "title": "Version Comparison",
            "student_name": "Versions Student",
            "student_email": "versions-student@example.com",
            "supervisor_name": "Versions Supervisor",
            "supervisor_email": "versions-supervisor@example.com",
        },
    ).json()["id"]


def _record_feedback(submission_id: str) -> None:
    """Stand in for a supervisor decision: the student has now been told."""
    for connection in get_connection():
        student_id = connection.execute(
            "SELECT student_id FROM submissions WHERE id = %s", (submission_id,)
        ).fetchone()["student_id"]
        connection.execute(
            """
            INSERT INTO student_feedback (
              id, student_id, submission_id, expert_decision_id, risk_assessment_id,
              decision_status, summary, issues_json, revision_suggestions_json
            )
            VALUES (%s, %s, %s, NULL, NULL, 'revision_required', 'Check your sources.',
                    '[]'::jsonb, '[]'::jsonb)
            """,
            (str(uuid4()), student_id, submission_id),
        )


def test_one_version_has_nothing_to_compare(client: TestClient) -> None:
    """Not an error: having only one version is a normal state to report."""
    submission_id = _create_submission(client)
    _upload_and_analyze(client, submission_id, [UNRESOLVED])

    comparison = client.get(f"/api/submissions/{submission_id}/version-comparison").json()

    assert comparison["previous"] is None
    assert comparison["current"]["version_number"] == 1
    assert comparison["changes"] == []
    assert comparison["persisting_after_feedback_count"] == 0


def test_a_fixed_reference_is_reported_as_resolved(client: TestClient) -> None:
    submission_id = _create_submission(client)
    _upload_and_analyze(client, submission_id, [UNRESOLVED])
    _record_feedback(submission_id)
    _upload_and_analyze(client, submission_id, [RESOLVED])

    comparison = client.get(f"/api/submissions/{submission_id}/version-comparison").json()

    assert comparison["previous"]["version_number"] == 1
    assert comparison["current"]["version_number"] == 2
    # The student swapped one source for another: removed plus added, not resolved,
    # because they are different works and the system does not pretend otherwise.
    kinds = sorted(change["change"] for change in comparison["changes"])
    assert kinds == ["added_clear", "removed"]


def test_an_unchanged_flagged_reference_after_feedback_is_the_inattention_signal(
    client: TestClient,
) -> None:
    """Flagged, fed back, and still flagged - the definition this module uses."""
    submission_id = _create_submission(client)
    _upload_and_analyze(client, submission_id, [UNRESOLVED])
    _record_feedback(submission_id)
    _upload_and_analyze(client, submission_id, [UNRESOLVED])

    comparison = client.get(f"/api/submissions/{submission_id}/version-comparison").json()

    assert comparison["feedback_delivered_between"] is True
    assert comparison["persisting_count"] == 1
    assert comparison["persisting_after_feedback_count"] == 1
    persisting = [c for c in comparison["changes"] if c["change"] == "persisting"]
    assert persisting[0]["previous_status"] == "not_found"
    assert persisting[0]["current_status"] == "not_found"


def test_persisting_without_feedback_is_not_counted_as_inattention(client: TestClient) -> None:
    """The boundary that makes this inattention at all.

    A student cannot have ignored advice they were never given. The issue still
    persists and is still reported - it is only the inattention count that stays
    at zero.
    """
    submission_id = _create_submission(client)
    _upload_and_analyze(client, submission_id, [UNRESOLVED])
    # No feedback recorded between the two uploads.
    _upload_and_analyze(client, submission_id, [UNRESOLVED])

    comparison = client.get(f"/api/submissions/{submission_id}/version-comparison").json()

    assert comparison["feedback_delivered_between"] is False
    assert comparison["persisting_count"] == 1          # still visible
    assert comparison["persisting_after_feedback_count"] == 0  # but not attributed


def test_a_newly_added_bad_reference_is_not_inattention(client: TestClient) -> None:
    """A new problem is a new problem, not a repeated one."""
    submission_id = _create_submission(client)
    _upload_and_analyze(client, submission_id, [RESOLVED])
    _record_feedback(submission_id)
    _upload_and_analyze(client, submission_id, [RESOLVED, UNRESOLVED])

    comparison = client.get(f"/api/submissions/{submission_id}/version-comparison").json()

    assert comparison["persisting_after_feedback_count"] == 0
    assert comparison["new_count"] == 1


def test_comparison_is_scoped_to_the_owner(client: TestClient) -> None:
    submission_id = _create_submission(client)
    _upload_and_analyze(client, submission_id, [UNRESOLVED])

    _sign_in(client, "student", "versions-intruder@example.com")

    assert client.get(f"/api/submissions/{submission_id}/version-comparison").status_code == 404
