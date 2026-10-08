from psycopg import Connection

from app.schemas.supervisors import (
    CommonIssueMetric,
    ConfidenceOutcomeMetric,
    CountMetric,
    ExpertFeedbackDatum,
    ReferenceCheckAccuracy,
    ReferenceVerdictTotals,
    RoutingCalibrationBand,
    SupervisorDashboard,
)

# Confidence bands for calibration. Boundaries are the routing threshold
# (HIGH_CONFIDENCE_THRESHOLD) and the midpoints either side of it, so the band a
# case falls in relates to the decision the system actually made about it.
CONFIDENCE_BANDS = (
    ("below 0.40", 0.0, 0.40),
    ("0.40-0.62", 0.40, 0.62),
    ("0.62-0.82", 0.62, 0.82),
    ("0.82 and above", 0.82, 1.01),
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
        reference_verdict_totals=_reference_verdict_totals(connection, supervisor_id),
        reference_check_accuracy=_reference_check_accuracy(connection, supervisor_id),
        routing_calibration=_routing_calibration(connection, supervisor_id),
        expert_feedback_dataset=_expert_feedback_dataset(connection, supervisor_id),
    )


def _rate(agree: int, disagree: int) -> float | None:
    """Agreement over the verdicts that actually took a side.

    `unsure` is excluded from the denominator rather than counted against the
    check: "not settled" is not the same as "wrong". None when nobody took a
    side, because a rate over an empty denominator is not a measurement.
    """
    decided = agree + disagree
    if decided == 0:
        return None
    return round(agree / decided, 3)


def _reference_verdict_totals(connection: Connection, supervisor_id: str) -> ReferenceVerdictTotals:
    """How much of this supervisor's automated checking has been human-confirmed.

    `unjudged` counts references in drafts this supervisor decided on that carry
    no verdict at all. It is reported beside the verdicts, never merged into
    them - see the note on the schema.
    """
    row = connection.execute(
        """
        SELECT
          COUNT(*) FILTER (WHERE v.verdict = 'agree') AS agree,
          COUNT(*) FILTER (WHERE v.verdict = 'disagree') AS disagree,
          COUNT(*) FILTER (WHERE v.verdict = 'unsure') AS unsure
        FROM reference_review_verdicts v
        JOIN expert_decisions ed ON ed.id = v.expert_decision_id
        WHERE ed.supervisor_id = %s
        """,
        (supervisor_id,),
    ).fetchone()
    agree, disagree, unsure = row["agree"], row["disagree"], row["unsure"]

    # Every reference in a decided draft is a reference that could have been
    # judged. The gap between that and the verdict count is what has not been
    # checked by a human.
    reachable = connection.execute(
        """
        SELECT COUNT(DISTINCT dr.id) AS n
        FROM expert_decisions ed
        JOIN review_queue_items rqi ON rqi.id = ed.review_queue_item_id
        JOIN document_references dr ON dr.parsed_document_id = rqi.parsed_document_id
        WHERE ed.supervisor_id = %s
        """,
        (supervisor_id,),
    ).fetchone()["n"]

    judged = agree + disagree + unsure
    return ReferenceVerdictTotals(
        judged=judged,
        unjudged=max(reachable - judged, 0),
        agree=agree,
        disagree=disagree,
        unsure=unsure,
        agreement_rate=_rate(agree, disagree),
    )


def _reference_check_accuracy(
    connection: Connection, supervisor_id: str
) -> list[ReferenceCheckAccuracy]:
    """Agreement grouped by what the automated check said.

    The assessed status is read from the verdict row rather than joined back to
    reference_verifications: it was frozen at the moment of judgement, so this
    stays correct after later runs add more verification rows.
    """
    rows = connection.execute(
        """
        SELECT
          v.assessed_source,
          v.assessed_status,
          COUNT(*) FILTER (WHERE v.verdict = 'agree') AS agree,
          COUNT(*) FILTER (WHERE v.verdict = 'disagree') AS disagree,
          COUNT(*) FILTER (WHERE v.verdict = 'unsure') AS unsure
        FROM reference_review_verdicts v
        JOIN expert_decisions ed ON ed.id = v.expert_decision_id
        WHERE ed.supervisor_id = %s
        GROUP BY v.assessed_source, v.assessed_status
        ORDER BY COUNT(*) DESC, v.assessed_source ASC, v.assessed_status ASC
        """,
        (supervisor_id,),
    ).fetchall()
    return [
        ReferenceCheckAccuracy(
            assessed_source=row["assessed_source"],
            assessed_status=row["assessed_status"],
            judged=row["agree"] + row["disagree"] + row["unsure"],
            agree=row["agree"],
            disagree=row["disagree"],
            unsure=row["unsure"],
            agreement_rate=_rate(row["agree"], row["disagree"]),
        )
        for row in rows
    ]


def _routing_calibration(
    connection: Connection, supervisor_id: str
) -> list[RoutingCalibrationBand]:
    """Does the confidence figure predict anything?

    Uses overrides_routing, which is already derived when a supervisor approves a
    draft that routing sent for review. It needs no new data and it is the one
    disagreement signal the system has always had and never aggregated.

    Bands with no decisions are still returned, with a null rate: showing the
    empty band is how a reader sees the evidence is thin rather than assuming
    the range was fine.
    """
    rows = connection.execute(
        """
        SELECT ra.confidence, ed.overrides_routing
        FROM expert_decisions ed
        JOIN risk_assessments ra ON ra.id = ed.risk_assessment_id
        WHERE ed.supervisor_id = %s
        """,
        (supervisor_id,),
    ).fetchall()

    bands = []
    for label, lower, upper in CONFIDENCE_BANDS:
        in_band = [row for row in rows if lower <= float(row["confidence"]) < upper]
        overridden = sum(1 for row in in_band if row["overrides_routing"])
        bands.append(
            RoutingCalibrationBand(
                band=label,
                decisions=len(in_band),
                overridden=overridden,
                override_rate=round(overridden / len(in_band), 3) if in_band else None,
            )
        )
    return bands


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
