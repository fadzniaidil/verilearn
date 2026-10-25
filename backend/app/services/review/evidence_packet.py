"""A readable, exportable record of one thesis version.

An export of stored records only. It must not recompute anything - a packet that
re-ran analysis would show a different answer from the one the decision was made
on, which is the thing it exists to prevent. Every field is read back from the
tables, and anything never recorded comes back null rather than being filled in.
"""

from datetime import datetime, timezone

from psycopg import Connection

from app.schemas.evidence_packet import AuditEntry, EvidencePacket, PacketDecision
from app.schemas.review import ExpertDecisionDetail, ReferenceVerdictDetail
from app.schemas.scoring import (
    RiskAssessmentDetail,
    RubricScoreDetail,
    RubricScoreOverrideDetail,
)
from app.services.parsing import reload_parsed_document
from app.services.review.overrides import list_rubric_overrides
from app.services.review.queue import list_reference_verdicts


def build_evidence_packet(connection: Connection, submission_id: str) -> EvidencePacket:
    """Assemble the packet for a submission's current version.

    Raises KeyError when the submission does not exist.
    """
    header = connection.execute(
        """
        SELECT
          s.id AS submission_id,
          s.title,
          s.programme,
          student.name AS student_name,
          supervisor.name AS supervisor_name,
          tv.id AS thesis_version_id,
          tv.version_number,
          tv.uploaded_at
        FROM submissions s
        JOIN users student ON student.id = s.student_id
        LEFT JOIN users supervisor ON supervisor.id = s.supervisor_id
        LEFT JOIN thesis_versions tv ON tv.id = s.current_version_id
        WHERE s.id = %s
        """,
        (submission_id,),
    ).fetchone()
    if header is None or header["thesis_version_id"] is None:
        raise KeyError(submission_id)

    parsed_row = connection.execute(
        """
        SELECT id FROM parsed_documents
        WHERE thesis_version_id = %s
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (header["thesis_version_id"],),
    ).fetchone()
    parsed = (
        reload_parsed_document(connection, parsed_row["id"]) if parsed_row is not None else None
    )

    risk_row = connection.execute(
        """
        SELECT id, rubric_score_id, parsed_document_id, thesis_version_id, risk_level,
               confidence, routing_decision, priority, explanation, uncertainty_flags,
               high_confidence_threshold, created_at
        FROM risk_assessments
        WHERE thesis_version_id = %s
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (header["thesis_version_id"],),
    ).fetchone()
    risk = RiskAssessmentDetail(**risk_row) if risk_row else None

    rubric = None
    if risk_row is not None:
        rubric_row = connection.execute(
            """
            SELECT id, parsed_document_id, thesis_version_id, existence_score,
                   credibility_score, relevance_score, accuracy_score, total_score,
                   explanation_json AS explanation, created_at
            FROM rubric_scores
            WHERE id = %s
            """,
            (risk_row["rubric_score_id"],),
        ).fetchone()
        if rubric_row is not None:
            rubric = RubricScoreDetail(
                **rubric_row,
                overrides=[
                    RubricScoreOverrideDetail(**override)
                    for override in list_rubric_overrides(connection, rubric_row["id"])
                ],
            )

    decision_rows = connection.execute(
        """
        SELECT ed.id, ed.review_queue_item_id, ed.submission_id, ed.risk_assessment_id,
               ed.supervisor_id, ed.decision_type, ed.comments, ed.overrides_routing,
               ed.created_at,
               tv.version_number AS thesis_version_number
        FROM expert_decisions ed
        LEFT JOIN risk_assessments ra ON ra.id = ed.risk_assessment_id
        LEFT JOIN thesis_versions tv ON tv.id = ra.thesis_version_id
        WHERE ed.submission_id = %s
        ORDER BY ed.created_at DESC, ed.id DESC
        """,
        (submission_id,),
    ).fetchall()
    decisions = []
    for row in decision_rows:
        fields = {key: value for key, value in row.items() if key != "thesis_version_number"}
        decisions.append(
            PacketDecision(
                decision=ExpertDecisionDetail(
                    **fields,
                    reference_verdicts=[
                        ReferenceVerdictDetail(**verdict)
                        for verdict in list_reference_verdicts(connection, row["id"])
                    ],
                ),
                thesis_version_number=row["thesis_version_number"],
            )
        )

    return EvidencePacket(
        submission_id=header["submission_id"],
        title=header["title"],
        programme=header["programme"],
        student_name=header["student_name"],
        supervisor_name=header["supervisor_name"],
        thesis_version_id=header["thesis_version_id"],
        version_number=header["version_number"],
        uploaded_at=header["uploaded_at"],
        generated_at=datetime.now(timezone.utc),
        parsed_document=parsed,
        rubric_score=rubric,
        risk_assessment=risk,
        decisions=decisions,
        audit_trail=_audit_trail(connection, submission_id, header["thesis_version_id"]),
    )


def _audit_trail(connection: Connection, submission_id: str, thesis_version_id: str) -> list[AuditEntry]:
    """Every recorded action for this submission, oldest first.

    Ordered by `created_at` then `id`: events written inside one transaction
    share a timestamp to the microsecond, and without the tiebreak the same
    packet could list them in a different order on each export.
    """
    rows = connection.execute(
        """
        SELECT ae.action, ae.entity_type, ae.entity_id, ae.actor_user_id,
               actor.name AS actor_name, ae.created_at
        FROM audit_events ae
        LEFT JOIN users actor ON actor.id = ae.actor_user_id
        WHERE ae.details_json->>'submission_id' = %s
           OR ae.entity_id = %s
           OR ae.entity_id IN (SELECT id FROM thesis_versions WHERE submission_id = %s)
           OR ae.entity_id IN (
                SELECT ed.id FROM expert_decisions ed WHERE ed.submission_id = %s
              )
           OR ae.entity_id IN (
                SELECT sf.id FROM student_feedback sf WHERE sf.submission_id = %s
              )
        ORDER BY ae.created_at ASC, ae.id ASC
        """,
        (submission_id, submission_id, submission_id, submission_id, submission_id),
    ).fetchall()
    return [AuditEntry(**row) for row in rows]
