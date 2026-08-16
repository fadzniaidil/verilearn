import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.analysis import (
    CitationDetail,
    ParsedDocumentDetail,
    ReferenceDetail,
    ReferenceVerificationDetail,
)
from app.schemas.review import (
    ExpertDecisionCreate,
    ExpertDecisionDetail,
    ReviewQueueDetail,
    ReviewQueueList,
    ReviewQueueSummary,
)
from app.schemas.scoring import RiskAssessmentDetail, RubricScoreDetail
from app.services.feedback import create_feedback_for_decision
from app.services.claims import get_latest_claim_analysis


class ReviewAlreadyDecidedError(Exception):
    """Raised when an expert tries to replace an existing final decision."""


def _new_id() -> str:
    return str(uuid4())


def list_review_queue(connection: Connection) -> ReviewQueueList:
    rows = connection.execute(
        """
        SELECT
          rqi.id,
          rqi.submission_id,
          s.title,
          student.name AS student_name,
          supervisor.name AS supervisor_name,
          rqi.status,
          rqi.priority,
          ra.risk_level,
          ra.confidence,
          rs.total_score,
          rqi.reason,
          rqi.created_at,
          rqi.updated_at
        FROM review_queue_items rqi
        JOIN submissions s ON s.id = rqi.submission_id
        JOIN users student ON student.id = s.student_id
        LEFT JOIN users supervisor ON supervisor.id = s.supervisor_id
        JOIN risk_assessments ra ON ra.id = rqi.risk_assessment_id
        JOIN rubric_scores rs ON rs.id = ra.rubric_score_id
        WHERE rqi.status IN ('pending', 'in_review')
        ORDER BY
          CASE rqi.priority WHEN 'high' THEN 0 ELSE 1 END,
          rqi.created_at ASC
        """,
    ).fetchall()
    return ReviewQueueList(items=[ReviewQueueSummary(**row) for row in rows])


def get_review_queue_detail(connection: Connection, review_queue_item_id: str) -> ReviewQueueDetail:
    item = _get_review_queue_summary(connection, review_queue_item_id)
    if item is None:
        raise KeyError(review_queue_item_id)

    parsed_document_id = connection.execute(
        "SELECT parsed_document_id FROM review_queue_items WHERE id = %s",
        (review_queue_item_id,),
    ).fetchone()["parsed_document_id"]
    risk_assessment_id = connection.execute(
        "SELECT risk_assessment_id FROM review_queue_items WHERE id = %s",
        (review_queue_item_id,),
    ).fetchone()["risk_assessment_id"]

    return ReviewQueueDetail(
        item=item,
        parsed_document=_get_parsed_document(connection, parsed_document_id),
        rubric_score=_get_rubric_score_for_risk(connection, risk_assessment_id),
        risk_assessment=_get_risk_assessment(connection, risk_assessment_id),
        decisions=_get_decisions(connection, review_queue_item_id),
        claim_analysis=get_latest_claim_analysis(connection, parsed_document_id),
    )


def create_expert_decision(
    connection: Connection,
    review_queue_item_id: str,
    payload: ExpertDecisionCreate,
) -> ExpertDecisionDetail:
    decision_id = _new_id()
    comments = payload.comments or "Approved by supervisor review."
    submission_status = {
        "approve": "approved",
        "reject": "rejected",
        "revision_required": "revision_required",
    }[payload.decision_type]

    with connection.transaction():
        queue_item = connection.execute(
            """
            SELECT rqi.id, rqi.submission_id, rqi.risk_assessment_id, rqi.status, ra.routing_decision
            FROM review_queue_items rqi
            JOIN risk_assessments ra ON ra.id = rqi.risk_assessment_id
            WHERE rqi.id = %s
            FOR UPDATE OF rqi
            """,
            (review_queue_item_id,),
        ).fetchone()
        if queue_item is None:
            raise KeyError(review_queue_item_id)
        if queue_item["status"] == "decided":
            raise ReviewAlreadyDecidedError(review_queue_item_id)

        supervisor_id = None
        if payload.supervisor_email:
            supervisor_id = _upsert_supervisor(
                connection,
                name=payload.supervisor_name or payload.supervisor_email,
                email=str(payload.supervisor_email),
            )
        overrides_routing = (
            payload.decision_type == "approve"
            and queue_item["routing_decision"] == "human_review_required"
        )
        connection.execute(
            """
            INSERT INTO expert_decisions (
              id,
              review_queue_item_id,
              submission_id,
              risk_assessment_id,
              supervisor_id,
              decision_type,
              comments,
              overrides_routing
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                decision_id,
                review_queue_item_id,
                queue_item["submission_id"],
                queue_item["risk_assessment_id"],
                supervisor_id,
                payload.decision_type,
                comments,
                overrides_routing,
            ),
        )
        connection.execute(
            """
            UPDATE review_queue_items
            SET status = 'decided', updated_at = NOW()
            WHERE id = %s
            """,
            (review_queue_item_id,),
        )
        connection.execute(
            """
            UPDATE submissions
            SET status = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (submission_status, queue_item["submission_id"]),
        )
        _insert_audit_event(
            connection,
            actor_user_id=supervisor_id,
            entity_id=decision_id,
            action="expert_decision_recorded",
            details={
                "review_queue_item_id": review_queue_item_id,
                "submission_id": queue_item["submission_id"],
                "decision_type": payload.decision_type,
                "overrides_routing": overrides_routing,
            },
        )
        feedback_id = create_feedback_for_decision(
            connection,
            expert_decision_id=decision_id,
            submission_id=queue_item["submission_id"],
            risk_assessment_id=queue_item["risk_assessment_id"],
            decision_type=payload.decision_type,
            decision_comments=comments,
        )
        _insert_audit_event(
            connection,
            actor_user_id=supervisor_id,
            entity_id=decision_id,
            action="expert_decision_feedback_created",
            details={
                "feedback_id": feedback_id,
                "submission_id": queue_item["submission_id"],
            },
        )

    return _get_decision(connection, decision_id)


def _get_review_queue_summary(connection: Connection, review_queue_item_id: str) -> ReviewQueueSummary | None:
    row = connection.execute(
        """
        SELECT
          rqi.id,
          rqi.submission_id,
          s.title,
          student.name AS student_name,
          supervisor.name AS supervisor_name,
          rqi.status,
          rqi.priority,
          ra.risk_level,
          ra.confidence,
          rs.total_score,
          rqi.reason,
          rqi.created_at,
          rqi.updated_at
        FROM review_queue_items rqi
        JOIN submissions s ON s.id = rqi.submission_id
        JOIN users student ON student.id = s.student_id
        LEFT JOIN users supervisor ON supervisor.id = s.supervisor_id
        JOIN risk_assessments ra ON ra.id = rqi.risk_assessment_id
        JOIN rubric_scores rs ON rs.id = ra.rubric_score_id
        WHERE rqi.id = %s
        """,
        (review_queue_item_id,),
    ).fetchone()
    return ReviewQueueSummary(**row) if row else None


def _get_parsed_document(connection: Connection, parsed_document_id: str) -> ParsedDocumentDetail:
    row = connection.execute(
        """
        SELECT
          id,
          thesis_version_id,
          parser_name,
          parser_version,
          source_format,
          status,
          paragraph_count,
          citation_count,
          reference_count,
          uncertainty_flags,
          created_at
        FROM parsed_documents
        WHERE id = %s
        """,
        (parsed_document_id,),
    ).fetchone()
    citation_rows = connection.execute(
        """
        SELECT
          id,
          raw_text,
          normalized_text,
          context_text,
          paragraph_index,
          character_start,
          character_end,
          extraction_confidence,
          uncertainty_flags
        FROM citations
        WHERE parsed_document_id = %s
        ORDER BY paragraph_index ASC, character_start ASC
        """,
        (parsed_document_id,),
    ).fetchall()
    reference_rows = connection.execute(
        """
        SELECT
          id,
          raw_text,
          title,
          authors_text,
          publication_year,
          doi,
          bibliography_index,
          extraction_confidence,
          uncertainty_flags
        FROM document_references
        WHERE parsed_document_id = %s
        ORDER BY bibliography_index ASC
        """,
        (parsed_document_id,),
    ).fetchall()
    verification_rows = connection.execute(
        """
        SELECT DISTINCT ON (reference_id)
          id,
          reference_id,
          source,
          status,
          matched_doi,
          matched_title,
          matched_authors_text,
          matched_publication_year,
          matched_venue,
          confidence,
          match_explanation,
          uncertainty_flags,
          evidence_json,
          created_at
        FROM reference_verifications
        WHERE parsed_document_id = %s
        ORDER BY reference_id, created_at DESC
        """,
        (parsed_document_id,),
    ).fetchall()
    verifications_by_reference_id = {
        row["reference_id"]: ReferenceVerificationDetail(**row) for row in verification_rows
    }

    return ParsedDocumentDetail(
        id=row["id"],
        thesis_version_id=row["thesis_version_id"],
        parser_name=row["parser_name"],
        parser_version=row["parser_version"],
        source_format=row["source_format"],
        status=row["status"],
        paragraph_count=row["paragraph_count"],
        citation_count=row["citation_count"],
        reference_count=row["reference_count"],
        uncertainty_flags=row["uncertainty_flags"],
        created_at=row["created_at"],
        citations=[CitationDetail(**citation) for citation in citation_rows],
        references=[
            ReferenceDetail(
                **reference,
                latest_verification=verifications_by_reference_id.get(reference["id"]),
            )
            for reference in reference_rows
        ],
    )


def _get_rubric_score_for_risk(connection: Connection, risk_assessment_id: str) -> RubricScoreDetail:
    row = connection.execute(
        """
        SELECT
          rs.id,
          rs.parsed_document_id,
          rs.thesis_version_id,
          rs.existence_score,
          rs.credibility_score,
          rs.relevance_score,
          rs.accuracy_score,
          rs.total_score,
          rs.explanation_json AS explanation,
          rs.created_at
        FROM rubric_scores rs
        JOIN risk_assessments ra ON ra.rubric_score_id = rs.id
        WHERE ra.id = %s
        """,
        (risk_assessment_id,),
    ).fetchone()
    return RubricScoreDetail(**row)


def _get_risk_assessment(connection: Connection, risk_assessment_id: str) -> RiskAssessmentDetail:
    row = connection.execute(
        """
        SELECT
          id,
          rubric_score_id,
          parsed_document_id,
          thesis_version_id,
          risk_level,
          confidence,
          routing_decision,
          priority,
          explanation,
          uncertainty_flags,
          created_at
        FROM risk_assessments
        WHERE id = %s
        """,
        (risk_assessment_id,),
    ).fetchone()
    return RiskAssessmentDetail(**row)


def _get_decisions(connection: Connection, review_queue_item_id: str) -> list[ExpertDecisionDetail]:
    rows = connection.execute(
        """
        SELECT
          id,
          review_queue_item_id,
          submission_id,
          risk_assessment_id,
          supervisor_id,
          decision_type,
          comments,
          overrides_routing,
          created_at
        FROM expert_decisions
        WHERE review_queue_item_id = %s
        ORDER BY created_at DESC
        """,
        (review_queue_item_id,),
    ).fetchall()
    return [ExpertDecisionDetail(**row) for row in rows]


def _get_decision(connection: Connection, decision_id: str) -> ExpertDecisionDetail:
    row = connection.execute(
        """
        SELECT
          id,
          review_queue_item_id,
          submission_id,
          risk_assessment_id,
          supervisor_id,
          decision_type,
          comments,
          overrides_routing,
          created_at
        FROM expert_decisions
        WHERE id = %s
        """,
        (decision_id,),
    ).fetchone()
    return ExpertDecisionDetail(**row)


def _upsert_supervisor(connection: Connection, *, name: str, email: str) -> str:
    existing = connection.execute(
        "SELECT id FROM users WHERE email = %s",
        (email,),
    ).fetchone()
    if existing:
        connection.execute(
            """
            UPDATE users
            SET name = %s,
                role = 'supervisor',
                username = COALESCE(username, %s),
                updated_at = NOW()
            WHERE id = %s
            """,
            (name, email.strip().lower(), existing["id"]),
        )
        return existing["id"]

    supervisor_id = _new_id()
    connection.execute(
        """
        INSERT INTO users (id, username, name, email, role, password_hash)
        VALUES (%s, %s, %s, %s, 'supervisor', 'disabled')
        """,
        (supervisor_id, email.strip().lower(), name, email),
    )
    return supervisor_id


def _insert_audit_event(
    connection: Connection,
    *,
    actor_user_id: str | None,
    entity_id: str,
    action: str,
    details: dict,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_events (
          id, actor_user_id, entity_type, entity_id, action, details_json
        )
        VALUES (%s, %s, 'expert_decision', %s, %s, %s::jsonb)
        """,
        (_new_id(), actor_user_id, entity_id, action, json.dumps(details)),
    )
