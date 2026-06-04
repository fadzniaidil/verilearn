from psycopg import Connection

from app.schemas.supervisors import (
    CommonIssueMetric,
    ConfidenceOutcomeMetric,
    CountMetric,
    ExpertFeedbackDatum,
    SupervisorDashboard,
)


def get_supervisor_dashboard(connection: Connection, supervisor_id: str) -> SupervisorDashboard:
    supervisor = connection.execute(
        "SELECT 1 FROM users WHERE id = %s AND role = 'supervisor'",
        (supervisor_id,),
    ).fetchone()
    if supervisor is None:
        raise KeyError(supervisor_id)

    assigned_submission_count = _scalar(
        connection,
        "SELECT COUNT(*) FROM submissions WHERE supervisor_id = %s",
        (supervisor_id,),
    )
    pending_review_count = _scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM review_queue_items rqi
        JOIN submissions s ON s.id = rqi.submission_id
        WHERE s.supervisor_id = %s AND rqi.status = 'pending'
        """,
        (supervisor_id,),
    )
    in_review_count = _scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM review_queue_items rqi
        JOIN submissions s ON s.id = rqi.submission_id
        WHERE s.supervisor_id = %s AND rqi.status = 'in_review'
        """,
        (supervisor_id,),
    )
    completed_decision_count = _scalar(
        connection,
        "SELECT COUNT(*) FROM expert_decisions WHERE supervisor_id = %s",
        (supervisor_id,),
    )
    auto_approved_count = _scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM risk_assessments ra
        JOIN thesis_versions tv ON tv.id = ra.thesis_version_id
        JOIN submissions s ON s.id = tv.submission_id
        WHERE s.supervisor_id = %s AND ra.routing_decision = 'auto_approved'
        """,
        (supervisor_id,),
    )

    return SupervisorDashboard(
        supervisor_id=supervisor_id,
        assigned_submission_count=assigned_submission_count,
        pending_review_count=pending_review_count,
        in_review_count=in_review_count,
        completed_decision_count=completed_decision_count,
        auto_approved_count=auto_approved_count,
        risk_trends=_risk_trends(connection, supervisor_id),
        decision_outcomes=_decision_outcomes(connection, supervisor_id),
        confidence_by_decision=_confidence_by_decision(connection, supervisor_id),
        common_issues=_common_issues(connection, supervisor_id),
        expert_feedback_dataset=_expert_feedback_dataset(connection, supervisor_id),
    )


def _risk_trends(connection: Connection, supervisor_id: str) -> list[CountMetric]:
    rows = connection.execute(
        """
        SELECT ra.risk_level AS label, COUNT(*) AS count
        FROM risk_assessments ra
        JOIN thesis_versions tv ON tv.id = ra.thesis_version_id
        JOIN submissions s ON s.id = tv.submission_id
        WHERE s.supervisor_id = %s
        GROUP BY ra.risk_level
        ORDER BY
          CASE ra.risk_level WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END
        """,
        (supervisor_id,),
    ).fetchall()
    return [CountMetric(label=row["label"], count=row["count"]) for row in rows]


def _decision_outcomes(connection: Connection, supervisor_id: str) -> list[CountMetric]:
    rows = connection.execute(
        """
        SELECT decision_type AS label, COUNT(*) AS count
        FROM expert_decisions
        WHERE supervisor_id = %s
        GROUP BY decision_type
        ORDER BY decision_type ASC
        """,
        (supervisor_id,),
    ).fetchall()
    return [CountMetric(label=row["label"], count=row["count"]) for row in rows]


def _confidence_by_decision(connection: Connection, supervisor_id: str) -> list[ConfidenceOutcomeMetric]:
    rows = connection.execute(
        """
        SELECT
          ed.decision_type,
          COUNT(*) AS count,
          COALESCE(AVG(ra.confidence), 0) AS average_confidence
        FROM expert_decisions ed
        JOIN risk_assessments ra ON ra.id = ed.risk_assessment_id
        WHERE ed.supervisor_id = %s
        GROUP BY ed.decision_type
        ORDER BY ed.decision_type ASC
        """,
        (supervisor_id,),
    ).fetchall()
    return [
        ConfidenceOutcomeMetric(
            decision_type=row["decision_type"],
            count=row["count"],
            average_confidence=round(float(row["average_confidence"]), 3),
        )
        for row in rows
    ]


def _common_issues(connection: Connection, supervisor_id: str) -> list[CommonIssueMetric]:
    rows = connection.execute(
        """
        SELECT issue_item->>'issue' AS issue, COUNT(*) AS count
        FROM student_feedback sf
        JOIN expert_decisions ed ON ed.id = sf.expert_decision_id
        CROSS JOIN LATERAL jsonb_array_elements(sf.issues_json) AS issue_item
        WHERE ed.supervisor_id = %s
        GROUP BY issue_item->>'issue'
        ORDER BY count DESC, issue ASC
        LIMIT 5
        """,
        (supervisor_id,),
    ).fetchall()
    return [CommonIssueMetric(issue=row["issue"], count=row["count"]) for row in rows]


def _expert_feedback_dataset(connection: Connection, supervisor_id: str) -> list[ExpertFeedbackDatum]:
    rows = connection.execute(
        """
        SELECT
          ed.submission_id,
          ra.risk_level,
          ra.confidence,
          ra.routing_decision,
          ed.decision_type,
          ed.overrides_routing,
          ed.created_at AS decided_at
        FROM expert_decisions ed
        JOIN risk_assessments ra ON ra.id = ed.risk_assessment_id
        WHERE ed.supervisor_id = %s
        ORDER BY ed.created_at DESC
        LIMIT 20
        """,
        (supervisor_id,),
    ).fetchall()
    return [ExpertFeedbackDatum(**row) for row in rows]


def _scalar(connection: Connection, query: str, params: tuple[str]) -> int:
    row = connection.execute(query, params).fetchone()
    return int(row["count"])
