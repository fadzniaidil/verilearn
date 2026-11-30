"""Every "latest verification per reference" query picks a source deliberately.

Crossref and the fabrication check answer different questions and are written in
the same transaction, so their rows share a `created_at` to the microsecond. A
query that orders by timestamp alone returns an arbitrary one of the two, and the
same submission can describe itself differently on consecutive reads.

Review Finding 4 named one instance of this, in student feedback. Fixing only the
named instance left three more live, one of which reached rubric scoring. These
tests cover the pattern rather than the instance: each writes both rows with an
identical timestamp and runs the assertions in BOTH insertion orders, because
with no tiebreak the physical row order is what decides the winner.
"""

import os
from collections.abc import Iterator
from uuid import uuid4

import pytest

from app.core.config import settings
from app.db.connection import get_connection

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")

SHARED_TIMESTAMP = "2026-02-02 00:00:00+00"
# A fabrication check re-run writes a strictly newer row. This is the case with
# real teeth: a tie can resolve either way by luck, but a newer AI row is
# unambiguously what "the latest verification" returns, so only a source filter
# gets the Crossref outcome back.
LATER_TIMESTAMP = "2026-02-03 00:00:00+00"


@pytest.fixture()
def connection() -> Iterator:
    original = settings.database_url
    settings.database_url = TEST_DATABASE_URL
    for conn in get_connection():
        conn.execute(
            """
            TRUNCATE
              reference_review_verdicts, rubric_score_overrides, claim_evidence_results,
              claims, claim_analysis_runs, audit_events, student_feedback, expert_decisions,
              review_queue_items, risk_assessments, rubric_scores, reference_verifications,
              citations, document_references, parsed_documents, thesis_versions,
              submissions, users
            RESTART IDENTITY CASCADE
            """
        )
        yield conn
    settings.database_url = original


def _seed(conn, *, ai_row_first: bool = False, ai_row_newer: bool = False) -> dict:
    """A verified-by-Crossref reference that also carries a fabrication verdict.

    `verified` is the discriminating status: no ai_plausibility row ever has it,
    so any consumer that accidentally reads the AI row sees something other than
    "verified" and the difference is visible.
    """
    ids = {key: str(uuid4()) for key in ("student", "submission", "version", "parsed", "reference")}
    conn.execute(
        "INSERT INTO users (id, username, name, email, role, password_hash)"
        " VALUES (%s, %s, 'S', %s, 'student', 'disabled')",
        (ids["student"], f"u-{ids['student'][:8]}", f"{ids['student'][:8]}@example.com"),
    )
    ids["supervisor"] = str(uuid4())
    conn.execute(
        "INSERT INTO users (id, username, name, email, role, password_hash)"
        " VALUES (%s, %s, 'Sup', %s, 'supervisor', 'disabled')",
        (ids["supervisor"], f"v-{ids['supervisor'][:8]}", f"{ids['supervisor'][:8]}@example.com"),
    )
    conn.execute(
        "INSERT INTO submissions (id, student_id, supervisor_id, title, status)"
        " VALUES (%s, %s, %s, 'T', 'uploaded')",
        (ids["submission"], ids["student"], ids["supervisor"]),
    )
    conn.execute(
        """
        INSERT INTO thesis_versions (id, submission_id, version_number, original_filename,
                                     file_path, upload_status, markdown_status)
        VALUES (%s, %s, 1, 'd.docx', '/tmp/d.docx', 'uploaded', 'pending')
        """,
        (ids["version"], ids["submission"]),
    )
    conn.execute(
        "UPDATE submissions SET current_version_id = %s WHERE id = %s",
        (ids["version"], ids["submission"]),
    )
    conn.execute(
        """
        INSERT INTO parsed_documents (id, thesis_version_id, parser_name, parser_version,
                                      source_format, status, extracted_text,
                                      paragraph_count, citation_count, reference_count)
        VALUES (%s, %s, 'p', '1', 'docx', 'parsed',
                'Our study shows that 42 of every 100 generated citations cannot be resolved (Smith, 2021).',
                1, 1, 1)
        """,
        (ids["parsed"], ids["version"]),
    )
    conn.execute(
        """
        INSERT INTO document_references (id, parsed_document_id, thesis_version_id, raw_text,
                                         title, authors_text, publication_year,
                                         bibliography_index, extraction_confidence)
        VALUES (%s, %s, %s, 'Smith, J. (2021). A paper.', 'A paper', 'Smith, J.', 2021, 1, 0.9)
        """,
        (ids["reference"], ids["parsed"], ids["version"]),
    )

    def _crossref() -> None:
        conn.execute(
            """
            INSERT INTO reference_verifications (id, reference_id, parsed_document_id,
              thesis_version_id, source, status, confidence, match_explanation, created_at)
            VALUES (%s, %s, %s, %s, 'crossref', 'verified', 0.95, 'matched', %s)
            """,
            (str(uuid4()), ids["reference"], ids["parsed"], ids["version"], SHARED_TIMESTAMP),
        )

    def _ai() -> None:
        conn.execute(
            """
            INSERT INTO reference_verifications (id, reference_id, parsed_document_id,
              thesis_version_id, source, status, confidence, match_explanation, created_at)
            VALUES (%s, %s, %s, %s, 'ai_plausibility', 'likely_genuine', 0.7, 'assessed', %s)
            """,
            (
                str(uuid4()),
                ids["reference"],
                ids["parsed"],
                ids["version"],
                LATER_TIMESTAMP if ai_row_newer else SHARED_TIMESTAMP,
            ),
        )

    if ai_row_first:
        _ai()
        _crossref()
    else:
        _crossref()
        _ai()
    return ids


@pytest.mark.parametrize(
    "seed_kwargs",
    [
        {"ai_row_first": False},
        {"ai_row_first": True},
        {"ai_row_newer": True},
    ],
    ids=["tie-crossref-first", "tie-ai-first", "ai-row-newer"],
)
def test_claim_analysis_reads_the_crossref_outcome(connection, seed_kwargs: dict) -> None:
    """The one that reached scoring.

    `_reference_evidence` branches on `verified` and `conflict`, both Crossref
    outcomes. An ai_plausibility row matches neither, so reading it silently
    downgraded a verified reference to "unverified" - and rubric relevance reads
    this analysis, so the wrong row changed the score.
    """
    from app.services.claims.analysis import analyze_claims

    ids = _seed(connection, **seed_kwargs)
    connection.execute(
        """
        INSERT INTO citations (id, parsed_document_id, thesis_version_id, raw_text,
                               normalized_text, context_text, paragraph_index,
                               extraction_confidence)
        VALUES (%s, %s, %s, '(Smith, 2021)', 'smith 2021', 'A claim (Smith, 2021).', 0, 0.9)
        """,
        (str(uuid4()), ids["parsed"], ids["version"]),
    )

    run = analyze_claims(connection, ids["submission"])

    statuses = [
        evidence.verification_status
        for claim in run.claims
        for evidence in claim.evidence
        if evidence.verification_status is not None
    ]
    # Non-vacuous: without this the assertion below passes on an empty list, and
    # an extractor that finds no claims would look like a query that reads the
    # right row.
    assert statuses, "expected at least one claim aligned to a verified reference"
    assert set(statuses) == {"verified"}, f"claim analysis read a non-Crossref row: {statuses}"


@pytest.mark.parametrize(
    "seed_kwargs",
    [
        {"ai_row_first": False},
        {"ai_row_first": True},
        {"ai_row_newer": True},
    ],
    ids=["tie-crossref-first", "tie-ai-first", "ai-row-newer"],
)
def test_evidence_workspace_reports_both_sources_separately(connection, seed_kwargs: dict) -> None:
    """Crossref is the verification status; the AI verdict sits beside it.

    Calls the real service rather than re-running the query inline - a test that
    restates the SQL it is checking proves only that the test and the code agree,
    which is not the same as either being right.

    A source Crossref cannot confirm is not thereby fabricated, so a supervisor
    needs both answers to tell those two cases apart.
    """
    from app.services.supervisors.evidence_workspace import get_evidence_workspace

    ids = _seed(connection, **seed_kwargs)

    workspace = get_evidence_workspace(connection, ids["supervisor"], ids["submission"])

    assert workspace.parser_uncertainty_flags == []
    assert len(workspace.references) == 1
    reference = workspace.references[0]
    assert reference.verification_status == "verified"
    assert reference.plausibility_status == "likely_genuine"


@pytest.mark.parametrize(
    "seed_kwargs",
    [
        {"ai_row_first": False},
        {"ai_row_first": True},
        {"ai_row_newer": True},
    ],
    ids=["tie-crossref-first", "tie-ai-first", "ai-row-newer"],
)
def test_knowledge_graph_keeps_both_verifications(connection, seed_kwargs: dict) -> None:
    """The graph emits one verification node per source, and one reference node.

    Picking "the latest" returned an arbitrary one of the two and dropped the
    other from the graph entirely.
    """
    from app.services.second_brain.graph import get_thesis_knowledge_graph

    ids = _seed(connection, **seed_kwargs)

    graph = get_thesis_knowledge_graph(connection, ids["submission"])

    verifications = [node for node in graph.nodes if node.node_type == "verification"]
    references = [node for node in graph.nodes if node.node_type == "reference"]
    assert len(references) == 1, "the reference node must not be duplicated per source"
    assert {node.status for node in verifications} == {"verified", "likely_genuine"}
    # And the edges match the nodes: no dangling or duplicated links.
    checked_by = [edge for edge in graph.edges if edge.relationship == "checked_by"]
    assert len(checked_by) == 2
    lists_reference = [edge for edge in graph.edges if edge.relationship == "lists_reference"]
    assert len(lists_reference) == 1
