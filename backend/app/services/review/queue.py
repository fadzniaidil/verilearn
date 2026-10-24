import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.analysis import (
    CitationDetail,
    ParsedDocumentDetail,
    ReferenceDetail,
    ReferenceVerificationDetail,
)
from app.services.second_brain.staging import sync_import_results
from app.schemas.review import (
    ExpertDecisionCreate,
    ExpertDecisionDetail,
    ReferenceVerdictDetail,
    ReviewQueueDetail,
    ReviewQueueList,
    ReviewQueueSummary,
    ReferenceCrawlRecommendationDetail,
)
from app.schemas.scoring import (
    RiskAssessmentDetail,
    RubricScoreDetail,
    RubricScoreOverrideDetail,
)
from app.services.review.comments import list_review_comments
from app.services.review.coverage import get_check_coverage
from app.services.review.overrides import list_rubric_overrides
from app.services.feedback import create_feedback_for_decision
from app.services.claims import get_latest_claim_analysis


class ReviewAlreadyDecidedError(Exception):
    """Raised when an expert tries to replace an existing final decision."""


class UnknownReferenceVerdictError(Exception):
    """A verdict named a reference that is not part of the draft under review.

    Rejected rather than skipped: a silently dropped verdict would leave the
    supervisor believing they recorded a judgement that was never stored.
    """

    def __init__(self, reference_ids: list[str]) -> None:
        super().__init__(", ".join(reference_ids))
        self.reference_ids = reference_ids


def _new_id() -> str:
    return str(uuid4())


def list_review_queue(
    connection: Connection,
    *,
    supervisor_id: str | None = None,
) -> ReviewQueueList:
    """The open review queue, optionally scoped to one supervisor's own students.

    The queue names students and their thesis titles, so an unscoped list is a
    roster of everyone under review. Callers pass the authenticated supervisor's
    id; None is the unscoped list and is for roles explicitly allowed to see it.

    A scoped list covers both roles the supervisor can hold: items they decide
    as main supervisor, and items they advise on as co-supervisor. Each row
    carries `viewer_role` so the two are distinguishable on screen - an adviser
    must not be offered decision controls that would be refused.
    """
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
          rqi.updated_at,
          CASE
            WHEN %s::text IS NULL THEN NULL
            WHEN s.supervisor_id = %s THEN 'main'
            ELSE 'co'
          END AS viewer_role
        FROM review_queue_items rqi
        JOIN submissions s ON s.id = rqi.submission_id
        JOIN users student ON student.id = s.student_id
        LEFT JOIN users supervisor ON supervisor.id = s.supervisor_id
        JOIN risk_assessments ra ON ra.id = rqi.risk_assessment_id
        JOIN rubric_scores rs ON rs.id = ra.rubric_score_id
        WHERE rqi.status IN ('pending', 'in_review')
          AND (
            %s::text IS NULL
            OR s.supervisor_id = %s
            OR EXISTS (
              SELECT 1 FROM student_supervisor_assignments a
              WHERE a.student_id = s.student_id
                AND a.supervisor_id = %s
                AND a.is_active
            )
          )
        -- A queue is time-sensitive work: newest arrivals lead by default.
        -- Reviewers may choose a risk or score order in the client table.
        ORDER BY rqi.created_at DESC
        """,
        (
            supervisor_id,
            supervisor_id,
            supervisor_id,
            supervisor_id,
            supervisor_id,
        ),
    ).fetchall()
    return ReviewQueueList(items=[ReviewQueueSummary(**row) for row in rows])


def get_review_queue_detail(
    connection: Connection,
    review_queue_item_id: str,
    *,
    viewer_role: str | None = None,
) -> ReviewQueueDetail:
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

    item.viewer_role = viewer_role

    return ReviewQueueDetail(
        item=item,
        parsed_document=_get_parsed_document(connection, parsed_document_id),
        rubric_score=_get_rubric_score_for_risk(connection, risk_assessment_id),
        risk_assessment=_get_risk_assessment(connection, risk_assessment_id),
        decisions=_get_decisions(connection, review_queue_item_id),
        claim_analysis=get_latest_claim_analysis(connection, parsed_document_id),
        check_coverage=get_check_coverage(connection, parsed_document_id),
        crawl_recommendations=_get_crawl_recommendations(connection, parsed_document_id),
        comments=list_review_comments(connection, review_queue_item_id).comments,
        council_deliberations=_get_council_deliberations(connection, item.submission_id),
    )


def _get_crawl_recommendations(
    connection: Connection, parsed_document_id: str
) -> list[ReferenceCrawlRecommendationDetail]:
    # Pick up any vault import results first, so "staged" never outlives an
    # import the vault has already finished.
    sync_import_results(connection)
    # Scoped to the reviewed parse: a submission re-analysed several times
    # holds one recommendation per stored copy of each reference.
    rows = connection.execute(
        """
        SELECT rcr.reference_id, dr.bibliography_index,
               dr.title AS submitted_title, dr.raw_text AS submitted_raw_text,
               rcr.source_db, rcr.candidate_title, rcr.candidate_doi,
               rcr.candidate_authors_json, rcr.candidate_year, rcr.candidate_url,
               rcr.match_confidence, rcr.status, rcr.created_at,
               COALESCE((rcr.evidence_json->>'candidate_count_checked')::integer, 0)
                 AS candidate_count_checked,
               rcr.evidence_json->>'best_candidate_title' AS best_candidate_title,
               rcr.evidence_json->>'best_candidate_source' AS best_candidate_source,
               (rcr.evidence_json->>'best_match_confidence')::double precision
                 AS best_match_confidence,
               rcr.evidence_json->>'best_candidate_url' AS best_candidate_url,
               (rcr.evidence_json->>'best_candidate_year')::integer AS best_candidate_year,
               rcr.evidence_json->'best_candidate_identity' AS best_candidate_identity,
               rcr.evidence_json->>'candidate_full_text_url' AS candidate_full_text_url,
               rcr.evidence_json->>'candidate_copy_kind' AS candidate_copy_kind,
               rcr.evidence_json->>'candidate_copy_label' AS candidate_copy_label,
               rcr.evidence_json->'venue_check' AS venue_check,
               rcr.evidence_json->>'candidate_license' AS candidate_license,
               rcr.evidence_json->'doi_resolution' AS doi_resolution,
               rcr.evidence_json->>'candidate_oa_status' AS candidate_oa_status,
               CASE WHEN sbs.id IS NULL THEN NULL ELSE jsonb_build_object(
                 'id', sbs.id, 'doi', sbs.doi, 'title', sbs.title, 'status', sbs.status,
                 'license', sbs.license, 'created_at', sbs.created_at,
                 'import_result_json', sbs.import_result_json
               ) END AS second_brain_staging
        FROM reference_crawl_recommendations rcr
        JOIN document_references dr ON dr.id = rcr.reference_id
        -- Staged once per DOI, so a paper another student cited shows as staged here too.
        LEFT JOIN second_brain_staging sbs ON lower(sbs.doi) = lower(rcr.candidate_doi)
        WHERE dr.parsed_document_id = %s
        ORDER BY dr.bibliography_index ASC
        """,
        (parsed_document_id,),
    ).fetchall()
    return [
        ReferenceCrawlRecommendationDetail(
            **{**row, "candidate_authors": row.pop("candidate_authors_json") or []}
        )
        for row in rows
    ]


def _record_reference_verdicts(
    connection: Connection,
    *,
    expert_decision_id: str,
    parsed_document_id: str,
    verdicts: list,
) -> None:
    """Store what the supervisor made of each automated reference assertion.

    The AI asserts per reference and the expert decision is per submission, so
    without these rows nothing records which flags a human actually accepted.
    That gap is what makes detection rate, false-positive rate, and AI/expert
    agreement uncomputable - see docs/improvement/02-capability-gaps.md.

    Only references belonging to the reviewed parsed document are accepted: a
    verdict must be about the draft under review, not an id from elsewhere.
    Unknown ids are rejected rather than ignored, because a silently dropped
    verdict would leave the supervisor believing they recorded one.

    The automated verdict being judged is copied onto the row. The verification
    rows are immutable, but a later run adds new ones, and freezing the assessed
    status keeps "what did the supervisor respond to" answerable later.
    """
    if not verdicts:
        return

    rows = connection.execute(
        """
        SELECT
          dr.id AS reference_id,
          rv.id AS verification_id,
          rv.source,
          rv.status
        FROM document_references dr
        LEFT JOIN LATERAL (
          SELECT id, source, status
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id
          ORDER BY
            -- Crossref is the primary record; the AI row is a second opinion on
            -- top of it, so it is the one a verdict is understood to judge when
            -- both exist.
            CASE rv.source WHEN 'ai_plausibility' THEN 0 ELSE 1 END,
            rv.created_at DESC,
            rv.id DESC
          LIMIT 1
        ) rv ON TRUE
        WHERE dr.parsed_document_id = %s
        """,
        (parsed_document_id,),
    ).fetchall()
    assessed = {row["reference_id"]: row for row in rows}

    unknown = [verdict.reference_id for verdict in verdicts if verdict.reference_id not in assessed]
    if unknown:
        raise UnknownReferenceVerdictError(unknown)

    for verdict in verdicts:
        row = assessed[verdict.reference_id]
        connection.execute(
            """
            INSERT INTO reference_review_verdicts (
              id, expert_decision_id, reference_id, reference_verification_id,
              assessed_source, assessed_status, verdict, note
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                _new_id(),
                expert_decision_id,
                verdict.reference_id,
                row["verification_id"],
                row["source"],
                row["status"],
                verdict.verdict,
                verdict.note,
            ),
        )


def list_reference_verdicts(connection: Connection, expert_decision_id: str) -> list[dict]:
    return connection.execute(
        """
        SELECT id, expert_decision_id, reference_id, reference_verification_id,
               assessed_source, assessed_status, verdict, note, created_at
        FROM reference_review_verdicts
        WHERE expert_decision_id = %s
        ORDER BY created_at ASC, id ASC
        """,
        (expert_decision_id,),
    ).fetchall()


def create_expert_decision(
    connection: Connection,
    review_queue_item_id: str,
    payload: ExpertDecisionCreate,
    *,
    supervisor_id: str | None = None,
) -> ExpertDecisionDetail:
    """Record an academic decision.

    `supervisor_id` comes from the authenticated session and is the authority on
    who decided. The supervisor name and email in the payload remain accepted for
    the older non-authenticated callers and tests, but a session identity always
    wins: an audit trail that can be told who decided by the request body is not
    an audit trail.
    """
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
            SELECT rqi.id, rqi.submission_id, rqi.parsed_document_id, rqi.risk_assessment_id,
                   rqi.status, ra.routing_decision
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

        # No re-initialisation here: supervisor_id is the authenticated caller,
        # passed in by the route. Resetting it to None - as this line used to -
        # silently discarded the session identity and fell back to whatever the
        # request body claimed, which is the opposite of the intended rule.
        if supervisor_id is None and payload.supervisor_email:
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
        _record_reference_verdicts(
            connection,
            expert_decision_id=decision_id,
            parsed_document_id=queue_item["parsed_document_id"],
            verdicts=payload.reference_verdicts,
        )
        feedback_id = create_feedback_for_decision(
            connection,
            expert_decision_id=decision_id,
            submission_id=queue_item["submission_id"],
            risk_assessment_id=queue_item["risk_assessment_id"],
            decision_type=payload.decision_type,
            decision_comments=comments,
            actor_user_id=supervisor_id,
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
    return RubricScoreDetail(
        **row,
        overrides=[
            RubricScoreOverrideDetail(**override)
            for override in list_rubric_overrides(connection, row["id"])
        ],
    )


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
    return [
        ExpertDecisionDetail(
            **row,
            reference_verdicts=[
                ReferenceVerdictDetail(**verdict)
                for verdict in list_reference_verdicts(connection, row["id"])
            ],
        )
        for row in rows
    ]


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
    return ExpertDecisionDetail(
        **row,
        reference_verdicts=[
            ReferenceVerdictDetail(**verdict)
            for verdict in list_reference_verdicts(connection, decision_id)
        ],
    )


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


def _get_council_deliberations(connection: Connection, submission_id: str) -> list:
    """Every council escalation recorded for this submission.

    Scoped to the submission rather than the queue item: a deliberation is about
    a reference, and the same reference survives across versions and review
    rounds. Tying it to one queue item would hide a reading the supervisor
    already paid for.
    """
    from app.schemas.review import CouncilDeliberationDetail
    from app.services.council import list_deliberations

    return [
        CouncilDeliberationDetail(**row)
        for row in list_deliberations(connection, submission_id=submission_id)
    ]
