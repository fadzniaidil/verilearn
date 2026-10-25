import json
from statistics import mean
from uuid import uuid4

from psycopg import Connection

from app.schemas.scoring import (
    ReviewQueueItemDetail,
    RiskAssessmentDetail,
    RubricScoreDetail,
    ScoringResult,
)
from app.core.config import settings
from app.services.learning import evaluate_priority_policy, get_learning_evidence, record_policy_application


# Kept as a module-level name because it is referenced across the codebase and in
# the documentation, but it now reads the configured value rather than fixing it.
# The threshold in force is written onto every risk assessment, so a routing
# decision stays reconstructable after the setting changes.
HIGH_CONFIDENCE_THRESHOLD = settings.high_confidence_threshold


def _new_id() -> str:
    return str(uuid4())


class NoReferencesToScoreError(Exception):
    """The submission was parsed, but no references were extracted from it.

    Distinct from a missing submission or a missing parsed document: the submission
    exists and has been analyzed, so the caller should be told to check parsing
    output rather than that the submission does not exist.
    """

    def __init__(self, submission_id: str) -> None:
        super().__init__(submission_id)
        self.submission_id = submission_id


class CurrentVersionNotAnalyzedError(Exception):
    """The submission's current version has no successful parse.

    Scoring used to fall back to whatever was parsed most recently for the
    submission, which after a resubmission meant silently scoring - and
    re-queueing - the version the student had already replaced. A supervisor
    would then be shown a risk assessment for a draft that no longer existed,
    labelled as the submission's current standing. Failing is the honest
    answer: analyse the current version first.
    """

    def __init__(self, submission_id: str) -> None:
        super().__init__(submission_id)
        self.submission_id = submission_id


def score_and_route_submission(
    connection: Connection,
    submission_id: str,
    *,
    actor_user_id: str | None = None,
) -> ScoringResult:
    parsed_document = _current_parsed_document(connection, submission_id)
    references = _references_with_latest_verifications(connection, parsed_document["id"])
    if not references:
        raise NoReferencesToScoreError(submission_id)

    claim_summary = _latest_claim_summary(connection, parsed_document["id"])
    score = _calculate_rubric(parsed_document, references, claim_summary)
    risk = _classify_risk(score["total_score"], score["confidence"], score["uncertainty_flags"])
    supervisor_row = connection.execute(
        "SELECT supervisor_id FROM submissions WHERE id = %s", (submission_id,)
    ).fetchone()
    supervisor_id = supervisor_row["supervisor_id"] if supervisor_row else None
    learning_policy = evaluate_priority_policy(
        risk["priority"],
        get_learning_evidence(connection, supervisor_id),
        eligible_for_human_review=risk["routing_decision"] == "human_review_required",
    )
    # Learning may only prioritize human work. It cannot change risk,
    # confidence, or eligibility for autonomous approval.
    if risk["routing_decision"] == "human_review_required":
        risk["priority"] = learning_policy.applied_priority
        if learning_policy.changed:
            risk["explanation"] = f'{risk["explanation"]} {learning_policy.explanation}'
    rubric_score_id = _new_id()
    risk_assessment_id = _new_id()
    review_queue_item_id = _new_id() if risk["routing_decision"] == "human_review_required" else None

    with connection.transaction():
        connection.execute(
            """
            INSERT INTO rubric_scores (
              id,
              parsed_document_id,
              thesis_version_id,
              existence_score,
              credibility_score,
              relevance_score,
              accuracy_score,
              total_score,
              explanation_json
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
            """,
            (
                rubric_score_id,
                parsed_document["id"],
                parsed_document["thesis_version_id"],
                score["existence_score"],
                score["credibility_score"],
                score["relevance_score"],
                score["accuracy_score"],
                score["total_score"],
                json.dumps(score["explanation"]),
            ),
        )
        connection.execute(
            """
            INSERT INTO risk_assessments (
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
              high_confidence_threshold
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
            """,
            (
                risk_assessment_id,
                rubric_score_id,
                parsed_document["id"],
                parsed_document["thesis_version_id"],
                risk["risk_level"],
                score["confidence"],
                risk["routing_decision"],
                risk["priority"],
                risk["explanation"],
                json.dumps(score["uncertainty_flags"]),
                risk["high_confidence_threshold"],
            ),
        )
        learning_application_id = record_policy_application(
            connection,
            risk_assessment_id=risk_assessment_id,
            supervisor_id=supervisor_id,
            policy=learning_policy,
        )
        review_queue_item = None
        if review_queue_item_id:
            review_queue_item = _upsert_review_queue_item(
                connection,
                review_queue_item_id=review_queue_item_id,
                submission_id=submission_id,
                thesis_version_id=parsed_document["thesis_version_id"],
                parsed_document_id=parsed_document["id"],
                risk_assessment_id=risk_assessment_id,
                priority=risk["priority"],
                reason=risk["explanation"],
            )

        submission_status = "approved" if risk["routing_decision"] == "auto_approved" else "review_required"
        connection.execute(
            """
            UPDATE submissions
            SET status = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (submission_status, submission_id),
        )
        _insert_audit_event(
            connection,
            actor_user_id=actor_user_id,
            entity_id=risk_assessment_id,
            action="risk_routed",
            details={
                "submission_id": submission_id,
                "parsed_document_id": parsed_document["id"],
                "risk_level": risk["risk_level"],
                "routing_decision": risk["routing_decision"],
                "total_score": score["total_score"],
                "confidence": score["confidence"],
                "learning_policy_application_id": learning_application_id,
                "learning_policy_version": learning_policy.policy_version,
                "learning_priority_changed": learning_policy.changed,
            },
        )

    return ScoringResult(
        submission_id=submission_id,
        rubric_score=_get_rubric_score(connection, rubric_score_id),
        risk_assessment=_get_risk_assessment(connection, risk_assessment_id),
        review_queue_item=review_queue_item,
    )


def _current_parsed_document(connection: Connection, submission_id: str) -> dict:
    """The parse of the submission's CURRENT version, or nothing.

    Scoped to current_version_id rather than "most recent parse for this
    submission" so a resubmission cannot be scored against the version it
    replaced. See CurrentVersionNotAnalyzedError.
    """
    submission = connection.execute(
        "SELECT current_version_id FROM submissions WHERE id = %s",
        (submission_id,),
    ).fetchone()
    if submission is None:
        raise KeyError(submission_id)
    if submission["current_version_id"] is None:
        raise CurrentVersionNotAnalyzedError(submission_id)

    row = connection.execute(
        """
        SELECT pd.id, pd.thesis_version_id, pd.status, pd.citation_count, pd.reference_count, pd.uncertainty_flags
        FROM parsed_documents pd
        WHERE pd.thesis_version_id = %s AND pd.status <> 'failed'
        ORDER BY pd.created_at DESC
        LIMIT 1
        """,
        (submission["current_version_id"],),
    ).fetchone()
    if row is None:
        raise CurrentVersionNotAnalyzedError(submission_id)
    return row


def _references_with_latest_verifications(connection: Connection, parsed_document_id: str) -> list[dict]:
    return connection.execute(
        """
        SELECT
          dr.id,
          dr.doi,
          dr.title,
          dr.authors_text,
          dr.publication_year,
          dr.extraction_confidence,
          rv.status AS verification_status,
          rv.confidence AS verification_confidence,
          rv.matched_doi,
          rv.matched_title,
          rv.matched_publication_year,
          rv.matched_venue,
          rv.uncertainty_flags AS verification_flags,
          plausibility.status AS plausibility_status
        FROM document_references dr
        -- Scoped to Crossref on purpose. The AI plausibility pass writes its own
        -- row against the same reference and is newer, so an unscoped "latest
        -- verification" would silently replace the authoritative Crossref record
        -- with a second opinion the rubric was never calibrated against.
        LEFT JOIN LATERAL (
          SELECT *
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id AND rv.source = 'crossref'
          ORDER BY rv.created_at DESC
          LIMIT 1
        ) rv ON TRUE
        LEFT JOIN LATERAL (
          SELECT status
          FROM reference_verifications
          WHERE reference_id = dr.id AND source = 'ai_plausibility'
          ORDER BY created_at DESC
          LIMIT 1
        ) plausibility ON TRUE
        WHERE dr.parsed_document_id = %s
        ORDER BY dr.bibliography_index ASC
        """,
        (parsed_document_id,),
    ).fetchall()


def _latest_claim_summary(connection: Connection, parsed_document_id: str) -> dict | None:
    return connection.execute(
        """
        SELECT id, claim_count, supported_count, review_required_count, uncertainty_flags
        FROM claim_analysis_runs
        WHERE parsed_document_id = %s
        ORDER BY created_at DESC LIMIT 1
        """,
        (parsed_document_id,),
    ).fetchone()


def _calculate_rubric(
    parsed_document: dict,
    references: list[dict],
    claim_summary: dict | None = None,
) -> dict:
    verification_statuses = [reference["verification_status"] for reference in references]
    verification_confidences = [
        float(reference["verification_confidence"])
        for reference in references
        if reference["verification_confidence"] is not None
    ]
    uncertainty_flags = list(parsed_document["uncertainty_flags"] or [])
    for reference in references:
        uncertainty_flags.extend(reference["verification_flags"] or [])
    if any(status is None for status in verification_statuses):
        uncertainty_flags.append("unverified_references_present")

    for reference in references:
        if reference.get("plausibility_status") == "likely_fabricated":
            uncertainty_flags.extend(["possible_ai_hallucination", "requires_human_review"])
        if reference["verification_status"] not in _EXISTENCE_BY_CROSSREF_STATUS:
            # Scored conservatively in `_existence_points`; surfaced here so the
            # gap reaches a supervisor instead of disappearing into an average.
            uncertainty_flags.append("unknown_verification_status")

    existence_score = _round_criterion([_existence_points(reference) for reference in references])
    credibility_score = _round_criterion(
        [_credibility_points(reference) for reference in references]
    )
    if claim_summary and claim_summary["claim_count"]:
        supported_ratio = claim_summary["supported_count"] / claim_summary["claim_count"]
        relevance_score = max(1, min(5, round(1 + supported_ratio * 4)))
        uncertainty_flags.extend(claim_summary["uncertainty_flags"] or [])
        if claim_summary["review_required_count"]:
            uncertainty_flags.append("claim_evidence_review_required")
        relevance_explanation = "Based on stored claim-to-citation and verified-reference alignment."
    else:
        relevance_score = _relevance_score(parsed_document, references, uncertainty_flags)
        relevance_explanation = "MVP proxy based on citation/reference coverage because claim analysis has not run."
    accuracy_score = _round_criterion(
        [_accuracy_points(reference) for reference in references]
    )
    total_score = existence_score + credibility_score + relevance_score + accuracy_score
    confidence = _overall_confidence(parsed_document, references, verification_confidences, uncertainty_flags)

    return {
        "existence_score": existence_score,
        "credibility_score": credibility_score,
        "relevance_score": relevance_score,
        "accuracy_score": accuracy_score,
        "total_score": total_score,
        "confidence": confidence,
        "uncertainty_flags": sorted(set(uncertainty_flags)),
        "explanation": {
            "existence": (
                "Based on Crossref existence states, adjusted by the AI fabrication check "
                "for references Crossref could not confirm."
            ),
            "credibility": "Based on DOI, venue, and Crossref match status. Indexing beyond Crossref is not yet assessed.",
            "relevance": relevance_explanation,
            "accuracy": "Based on DOI/year conflicts and metadata agreement with Crossref.",
        },
    }


#: Crossref outcome -> existence points. `None` means no verification has run.
_EXISTENCE_BY_CROSSREF_STATUS: dict[str | None, float] = {
    "verified": 5.0,
    "uncertain": 2.5,
    "lookup_failed": 1.5,
    "not_found": 0.5,
    "conflict": 0.5,
    None: 1.0,
}


def _existence_points(reference: dict) -> float:
    """Score whether a reference exists, from Crossref first and the AI second.

    Crossref is authoritative. The AI plausibility verdict only adjusts the
    unconfirmed cases, and only in the direction its evidence supports:

    - `likely_fabricated` collapses existence to zero. It is the strongest signal
      available that the work does not exist, and it always carries a human-review
      flag as well, so it prioritises a supervisor rather than deciding alone.
    - `likely_genuine` partially rehabilitates a reference Crossref could not find,
      because unindexed books, theses, and regional journals are legitimately
      absent. It never reaches the score of an actually verified reference.
    - `indeterminate` changes nothing, which is the point of that verdict.
    """
    status = reference["verification_status"]
    if status not in _EXISTENCE_BY_CROSSREF_STATUS:
        # Unknown status: score conservatively rather than crash a whole run, and
        # let the flag carry it to a human instead of hiding the gap.
        return 1.0
    points = _EXISTENCE_BY_CROSSREF_STATUS[status]

    plausibility = reference.get("plausibility_status")
    if plausibility == "likely_fabricated":
        return 0.0
    if plausibility == "likely_genuine" and status != "verified":
        return min(points + 1.0, 3.0)
    return points


def _credibility_points(reference: dict) -> float:
    status = reference["verification_status"]
    if status == "verified":
        points = 4.0
        if reference["matched_doi"]:
            points += 0.5
        if reference["matched_venue"]:
            points += 0.5
        return points
    if status == "uncertain":
        return 2.5 if reference["matched_venue"] else 2.0
    if status == "lookup_failed":
        return 1.5
    if status is None:
        return 1.0
    return 0.5


def _relevance_score(parsed_document: dict, references: list[dict], uncertainty_flags: list[str]) -> int:
    uncertainty_flags.append("limited_relevance_analysis")
    citation_count = int(parsed_document["citation_count"] or 0)
    reference_count = len(references)
    if citation_count == 0 or reference_count == 0:
        return 1
    coverage = min(citation_count, reference_count) / max(citation_count, reference_count)
    if coverage >= settings.high_coverage_threshold:
        return 3
    if coverage >= 0.5:
        return 2
    return 1


def _accuracy_points(reference: dict) -> float:
    status = reference["verification_status"]
    flags = reference["verification_flags"] or []
    if status == "verified":
        return 5.0
    if status == "uncertain":
        return 2.5
    if status == "lookup_failed":
        return 1.5
    if status is None:
        return 1.0
    if "doi_conflict" in flags or "publication_year_conflict" in flags:
        return 0.0
    return 0.5


def _overall_confidence(
    parsed_document: dict,
    references: list[dict],
    verification_confidences: list[float],
    uncertainty_flags: list[str],
) -> float:
    if not verification_confidences:
        return 0.2
    verified_ratio = sum(
        1 for reference in references if reference["verification_status"] == "verified"
    ) / len(references)
    confidence = mean(verification_confidences) * 0.75 + verified_ratio * 0.25
    if parsed_document["status"] != "parsed":
        confidence -= 0.2
    if "limited_relevance_analysis" in uncertainty_flags:
        confidence -= 0.08
    return round(max(0.0, min(confidence, 0.99)), 3)


def _classify_risk(
    total_score: int,
    confidence: float,
    uncertainty_flags: list[str],
    *,
    high_confidence_threshold: float | None = None,
) -> dict:
    if total_score <= 8:
        risk_level = "high"
        priority = "high"
    elif total_score <= 14:
        risk_level = "medium"
        priority = "normal"
    else:
        risk_level = "low"
        priority = "normal"

    # Read at call time, not at import: a configured threshold that only took
    # effect after a restart would be a setting in name only.
    threshold = (
        settings.high_confidence_threshold
        if high_confidence_threshold is None
        else high_confidence_threshold
    )
    review_worthy_flags = _review_worthy_flags(uncertainty_flags)
    high_confidence = confidence >= threshold and not review_worthy_flags
    routing_decision = (
        "auto_approved"
        if risk_level == "low" and high_confidence
        else "human_review_required"
    )
    if risk_level == "high":
        explanation = "High-risk rubric score requires prioritized supervisor review."
    elif risk_level == "medium":
        explanation = "Medium-risk rubric score requires supervisor review."
    elif review_worthy_flags:
        explanation = (
            "Low-risk score has uncertain or conflicting signals that require supervisor review."
        )
    elif routing_decision == "human_review_required":
        explanation = "Low-risk score is not high-confidence enough for auto-approval."
    else:
        explanation = "Low-risk, high-confidence reference checks are auto-approved and logged."

    return {
        "risk_level": risk_level,
        "priority": priority,
        "routing_decision": routing_decision,
        "high_confidence_threshold": threshold,
        "explanation": explanation,
    }


def _review_worthy_flags(flags: list[str]) -> set[str]:
    return set(flags) - {"limited_relevance_analysis"}


def _round_criterion(values: list[float]) -> int:
    if not values:
        return 0
    return round(mean(values))


def _upsert_review_queue_item(
    connection: Connection,
    *,
    review_queue_item_id: str,
    submission_id: str,
    thesis_version_id: str,
    parsed_document_id: str,
    risk_assessment_id: str,
    priority: str,
    reason: str,
) -> ReviewQueueItemDetail:
    """One open queue item per thesis version, however often scoring runs.

    Re-scoring used to insert a second pending item every time, so a supervisor's
    queue silently refilled with duplicates of work already done - including
    drafts they had already decided on. A supervisor's attention is the scarcest
    resource in the system, so scoring points the existing open item at the new
    assessment instead of adding another.

    An item that already carries a decision is left alone: the decision was made
    against a specific assessment and re-opening it would erase that.
    """
    existing = connection.execute(
        """
        SELECT rqi.id, rqi.status
        FROM review_queue_items rqi
        JOIN risk_assessments ra ON ra.id = rqi.risk_assessment_id
        WHERE rqi.submission_id = %s AND ra.thesis_version_id = %s
        ORDER BY rqi.created_at DESC
        LIMIT 1
        """,
        (submission_id, thesis_version_id),
    ).fetchone()

    if existing is not None and existing["status"] == "pending":
        connection.execute(
            """
            UPDATE review_queue_items
            SET risk_assessment_id = %s,
                parsed_document_id = %s,
                priority = %s,
                reason = %s,
                updated_at = NOW()
            WHERE id = %s
            """,
            (risk_assessment_id, parsed_document_id, priority, reason, existing["id"]),
        )
        return _get_review_queue_item(connection, existing["id"])

    if existing is not None:
        # Already decided for this version. Return the decided item rather than
        # queueing the same draft again; a new version creates a new item.
        return _get_review_queue_item(connection, existing["id"])

    connection.execute(
        """
        INSERT INTO review_queue_items (
          id,
          submission_id,
          parsed_document_id,
          risk_assessment_id,
          status,
          priority,
          reason
        )
        VALUES (%s, %s, %s, %s, 'pending', %s, %s)
        """,
        (
            review_queue_item_id,
            submission_id,
            parsed_document_id,
            risk_assessment_id,
            priority,
            reason,
        ),
    )
    return _get_review_queue_item(connection, review_queue_item_id)


def _get_rubric_score(connection: Connection, rubric_score_id: str) -> RubricScoreDetail:
    row = connection.execute(
        """
        SELECT
          id,
          parsed_document_id,
          thesis_version_id,
          existence_score,
          credibility_score,
          relevance_score,
          accuracy_score,
          total_score,
          explanation_json AS explanation,
          created_at
        FROM rubric_scores
        WHERE id = %s
        """,
        (rubric_score_id,),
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
          high_confidence_threshold,
          created_at
        FROM risk_assessments
        WHERE id = %s
        """,
        (risk_assessment_id,),
    ).fetchone()
    return RiskAssessmentDetail(**row)


def _get_review_queue_item(connection: Connection, review_queue_item_id: str) -> ReviewQueueItemDetail:
    row = connection.execute(
        """
        SELECT
          id,
          submission_id,
          parsed_document_id,
          risk_assessment_id,
          status,
          priority,
          reason,
          created_at,
          updated_at
        FROM review_queue_items
        WHERE id = %s
        """,
        (review_queue_item_id,),
    ).fetchone()
    return ReviewQueueItemDetail(**row)


def _insert_audit_event(
    connection: Connection,
    *,
    entity_id: str,
    action: str,
    details: dict,
    actor_user_id: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_events (
          id, actor_user_id, entity_type, entity_id, action, details_json
        )
        VALUES (%s, %s, 'risk_assessment', %s, %s, %s::jsonb)
        """,
        (_new_id(), actor_user_id, entity_id, action, json.dumps(details)),
    )
