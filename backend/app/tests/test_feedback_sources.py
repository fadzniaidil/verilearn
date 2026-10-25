"""Database-backed tests for the verification evidence student feedback reads.

The pure-function tests in test_feedback_generation.py hand _feedback_issues a
dict and therefore never exercise the query that builds it. That query is where
the interesting failure lives: two sources speak about the same reference, and a
single "latest row per reference" lookup silently let the newer AI row stand in
for the Crossref evidence - or the reverse, since both rows are written in one
transaction and share a created_at to the microsecond.

These tests write both rows with an identical timestamp on purpose. A query that
depends on their order cannot pass them twice in a row.
"""

import os
from collections.abc import Iterator
from uuid import uuid4

import pytest

from app.core.config import settings
from app.db.connection import get_connection
from app.services.feedback.student import create_feedback_for_decision

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")

SHARED_TIMESTAMP = "2026-01-01 00:00:00+00"


@pytest.fixture()
def connection() -> Iterator:
    original = settings.database_url
    settings.database_url = TEST_DATABASE_URL
    for conn in get_connection():
        conn.execute(
            """
            TRUNCATE
              audit_events, student_feedback, expert_decisions, review_queue_items,
              risk_assessments, rubric_scores, reference_verifications,
              citations, document_references, parsed_documents, thesis_versions,
              submissions, users
            RESTART IDENTITY CASCADE
            """
        )
        yield conn
    settings.database_url = original


def _seed(
    conn,
    *,
    crossref_status: str,
    plausibility: str | None,
    plausibility_flags: str = "[]",
    ai_row_first: bool = False,
) -> dict:
    """One submission, one reference, and the verification rows under test."""
    ids = {key: str(uuid4()) for key in
           ("student", "submission", "version", "parsed", "reference", "rubric", "risk", "queue")}

    conn.execute(
        "INSERT INTO users (id, username, name, email, role, password_hash) VALUES (%s, %s, %s, %s, 'student', 'disabled')",
        (ids["student"], f"s-{ids['student'][:8]}", "Test Student", f"{ids['student'][:8]}@example.com"),
    )
    conn.execute(
        """
        INSERT INTO submissions (id, student_id, title, status, current_version_id)
        VALUES (%s, %s, 'Test thesis', 'review_required', NULL)
        """,
        (ids["submission"], ids["student"]),
    )
    conn.execute(
        """
        INSERT INTO thesis_versions (id, submission_id, version_number, original_filename, file_path,
                                     upload_status, markdown_status)
        VALUES (%s, %s, 1, 'draft.docx', '/tmp/draft.docx', 'uploaded', 'pending')
        """,
        (ids["version"], ids["submission"]),
    )
    conn.execute("UPDATE submissions SET current_version_id = %s WHERE id = %s", (ids["version"], ids["submission"]))
    conn.execute(
        """
        INSERT INTO parsed_documents (id, thesis_version_id, parser_name, parser_version, source_format, status,
                                      paragraph_count, citation_count, reference_count)
        VALUES (%s, %s, 'test-parser', '1.0', 'docx', 'parsed', 5, 1, 1)
        """,
        (ids["parsed"], ids["version"]),
    )
    conn.execute(
        """
        INSERT INTO document_references (id, parsed_document_id, thesis_version_id, raw_text, title,
                                         bibliography_index, extraction_confidence)
        VALUES (%s, %s, %s, 'Karpova, E. (2021). A paper.', 'A paper', 1, 0.9)
        """,
        (ids["reference"], ids["parsed"], ids["version"]),
    )

    # Both verification rows carry the SAME created_at, exactly as the real
    # pipeline writes them inside one transaction. With no tiebreak a query
    # falls back to physical row order, so ai_row_first flips that order: the
    # same assertions must hold either way, or the query depends on luck.
    def _insert_crossref() -> None:
        conn.execute(
            """
            INSERT INTO reference_verifications (id, reference_id, parsed_document_id, thesis_version_id, source,
                                                 status, confidence, match_explanation, created_at)
            VALUES (%s, %s, %s, %s, 'crossref', %s, 0.1, 'No Crossref work matched this reference.', %s)
            """,
            (str(uuid4()), ids["reference"], ids["parsed"], ids["version"], crossref_status, SHARED_TIMESTAMP),
        )

    def _insert_ai() -> None:
        if plausibility is None:
            return
        conn.execute(
            """
            INSERT INTO reference_verifications (id, reference_id, parsed_document_id, thesis_version_id, source,
                                                 status, confidence, match_explanation, uncertainty_flags, created_at)
            VALUES (%s, %s, %s, %s, 'ai_plausibility', %s, 0.7, 'Model assessment recorded.', %s::jsonb, %s)
            """,
            (str(uuid4()), ids["reference"], ids["parsed"], ids["version"], plausibility,
             plausibility_flags, SHARED_TIMESTAMP),
        )

    if ai_row_first:
        _insert_ai()
        _insert_crossref()
    else:
        _insert_crossref()
        _insert_ai()

    conn.execute(
        """
        INSERT INTO rubric_scores (id, parsed_document_id, thesis_version_id, existence_score, credibility_score,
                                   relevance_score, accuracy_score, total_score)
        VALUES (%s, %s, %s, 2, 2, 1, 2, 7)
        """,
        (ids["rubric"], ids["parsed"], ids["version"]),
    )
    conn.execute(
        """
        INSERT INTO risk_assessments (id, rubric_score_id, parsed_document_id, thesis_version_id, risk_level,
                                      confidence, routing_decision, priority, explanation)
        VALUES (%s, %s, %s, %s, 'high', 0.24, 'human_review_required', 'high', 'High risk.')
        """,
        (ids["risk"], ids["rubric"], ids["parsed"], ids["version"]),
    )
    conn.execute(
        """
        INSERT INTO review_queue_items (id, submission_id, parsed_document_id, risk_assessment_id, status,
                                        priority, reason)
        VALUES (%s, %s, %s, %s, 'pending', 'high', 'High risk.')
        """,
        (ids["queue"], ids["submission"], ids["parsed"], ids["risk"]),
    )
    return ids


def _issues_for(conn, **seed_kwargs) -> list[dict]:
    ids = _seed(conn, **seed_kwargs)
    decision_id = str(uuid4())
    conn.execute(
        """
        INSERT INTO expert_decisions (id, review_queue_item_id, submission_id, risk_assessment_id,
                                      supervisor_id, decision_type, comments)
        VALUES (%s, %s, %s, %s, NULL, 'revision_required', 'Please check reference 1.')
        """,
        (decision_id, ids["queue"], ids["submission"], ids["risk"]),
    )
    create_feedback_for_decision(
        conn,
        expert_decision_id=decision_id,
        submission_id=ids["submission"],
        risk_assessment_id=ids["risk"],
        decision_type="revision_required",
        decision_comments="Please check reference 1.",
    )
    row = conn.execute(
        "SELECT issues_json FROM student_feedback WHERE submission_id = %s", (ids["submission"],)
    ).fetchone()
    return row["issues_json"]


def test_fabricated_and_genuine_references_do_not_read_alike(connection) -> None:
    """The distinction the fabrication check exists to make must survive to the student."""
    fabricated = _issues_for(connection, crossref_status="not_found", plausibility="likely_fabricated")
    connection.execute("TRUNCATE student_feedback, expert_decisions CASCADE")
    genuine = _issues_for(connection, crossref_status="not_found", plausibility="likely_genuine")

    assert fabricated[0]["issue"] != genuine[0]["issue"]
    assert "may not exist" in fabricated[0]["issue"]
    assert "consistent with a real work" in genuine[0]["issue"]


def test_genuine_assessment_does_not_ask_the_student_to_act(connection) -> None:
    issues = _issues_for(connection, crossref_status="not_found", plausibility="likely_genuine")
    assert "No action is needed" in issues[0]["issue"]


def test_unindexed_reference_is_described_as_normal(connection) -> None:
    issues = _issues_for(connection, crossref_status="not_found", plausibility="indeterminate")
    assert "normal for books, theses, and regional journals" in issues[0]["issue"]


def test_check_that_did_not_run_says_so(connection) -> None:
    """An unrun check must never read as a check that found nothing wrong."""
    issues = _issues_for(
        connection,
        crossref_status="not_found",
        plausibility="indeterminate",
        plausibility_flags='["ai_plausibility_unavailable", "requires_human_review"]',
    )
    assert "could not run" in issues[0]["issue"]
    assert "did not run" in issues[0]["evidence"]


@pytest.mark.parametrize("ai_row_first", [False, True], ids=["crossref-written-first", "ai-written-first"])
def test_crossref_evidence_is_not_replaced_by_the_ai_row(connection, ai_row_first: bool) -> None:
    """Both sources reach the student, whichever row happens to be stored first.

    This is the regression guard for the original defect: a lookup without a
    source filter returned whichever of the two tied rows the table handed back,
    so the same submission could describe itself differently on two runs.
    """
    issues = _issues_for(
        connection,
        crossref_status="not_found",
        plausibility="likely_fabricated",
        ai_row_first=ai_row_first,
    )
    evidence = issues[0]["evidence"]
    assert "No Crossref work matched this reference." in evidence
    assert "Automated existence check: likely fabricated." in evidence
    assert "may not exist" in issues[0]["issue"]


def test_reference_without_an_ai_assessment_keeps_the_crossref_wording(connection) -> None:
    issues = _issues_for(connection, crossref_status="not_found", plausibility=None)
    assert "could not be matched in Crossref" in issues[0]["issue"]
