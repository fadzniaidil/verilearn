import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.feedback import FeedbackIssue, StudentFeedbackDetail, StudentFeedbackList


def _new_id() -> str:
    return str(uuid4())


def create_feedback_for_decision(
    connection: Connection,
    *,
    expert_decision_id: str,
    submission_id: str,
    risk_assessment_id: str,
    decision_type: str,
    decision_comments: str,
) -> str:
    context = connection.execute(
        """
        SELECT s.student_id, s.title, rqi.parsed_document_id
        FROM submissions s
        JOIN review_queue_items rqi ON rqi.submission_id = s.id
        WHERE s.id = %s AND rqi.risk_assessment_id = %s
        """,
        (submission_id, risk_assessment_id),
    ).fetchone()
    if context is None:
        raise KeyError(submission_id)

    references = connection.execute(
        """
        SELECT
          dr.id,
          dr.raw_text,
          dr.title,
          rv.status AS verification_status,
          rv.match_explanation,
          rv.uncertainty_flags
        FROM document_references dr
        LEFT JOIN LATERAL (
          SELECT *
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id
          ORDER BY rv.created_at DESC
          LIMIT 1
        ) rv ON TRUE
        WHERE dr.parsed_document_id = %s
        ORDER BY dr.bibliography_index ASC
        """,
        (context["parsed_document_id"],),
    ).fetchall()

    issues = _feedback_issues(references)
    suggestions = _revision_suggestions(decision_type, issues, decision_comments)
    feedback_id = _new_id()
    decision_status = {
        "approve": "approved",
        "reject": "rejected",
        "revision_required": "revision_required",
    }[decision_type]
    summary = _summary(context["title"], decision_status, decision_comments)

    connection.execute(
        """
        INSERT INTO student_feedback (
          id,
          student_id,
          submission_id,
          expert_decision_id,
          risk_assessment_id,
          decision_status,
          summary,
          issues_json,
          revision_suggestions_json
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
        """,
        (
            feedback_id,
            context["student_id"],
            submission_id,
            expert_decision_id,
            risk_assessment_id,
            decision_status,
            summary,
            json.dumps(issues),
            json.dumps(suggestions),
        ),
    )
    connection.execute(
        """
        INSERT INTO audit_events (
          id, actor_user_id, entity_type, entity_id, action, details_json
        )
        VALUES (%s, NULL, 'student_feedback', %s, 'student_feedback_created', %s::jsonb)
        """,
        (
            _new_id(),
            feedback_id,
            json.dumps(
                {
                    "submission_id": submission_id,
                    "expert_decision_id": expert_decision_id,
                    "decision_status": decision_status,
                    "issue_count": len(issues),
                }
            ),
        ),
    )
    return feedback_id


def get_student_feedback(connection: Connection, student_id: str) -> StudentFeedbackList:
    exists = connection.execute(
        "SELECT 1 FROM users WHERE id = %s AND role = 'student'",
        (student_id,),
    ).fetchone()
    if exists is None:
        raise KeyError(student_id)

    rows = connection.execute(
        """
        SELECT
          id,
          student_id,
          submission_id,
          expert_decision_id,
          risk_assessment_id,
          decision_status,
          summary,
          issues_json AS issues,
          revision_suggestions_json AS revision_suggestions,
          created_at
        FROM student_feedback
        WHERE student_id = %s
        ORDER BY created_at DESC
        """,
        (student_id,),
    ).fetchall()

    return StudentFeedbackList(
        student_id=student_id,
        feedback=[StudentFeedbackDetail(**row) for row in rows],
    )


def _feedback_issues(references: list[dict]) -> list[dict]:
    issues = []
    for reference in references:
        status = reference["verification_status"] or "not_verified"
        flags = reference["uncertainty_flags"] or []
        if status == "verified" and not flags:
            continue

        if "doi_conflict" in flags and "publication_year_conflict" in flags:
            issue = "The DOI and publication year conflict with the matched metadata."
        elif "doi_conflict" in flags:
            issue = "The DOI conflicts with the matched metadata."
        elif "publication_year_conflict" in flags:
            issue = "The publication year conflicts with the matched metadata."
        elif status == "not_found":
            issue = "The reference could not be matched in Crossref during review."
        elif status == "conflict":
            issue = "The extracted reference conflicts with matched metadata."
        elif status == "lookup_failed":
            issue = "Reference lookup failed and needs manual checking."
        elif status == "uncertain":
            issue = "The reference has a possible match, but confidence is low."
        else:
            issue = "The reference still needs manual verification."

        issues.append(
            {
                "reference_id": reference["id"],
                "citation_or_reference": reference["raw_text"],
                "issue": issue,
                "evidence": reference["match_explanation"] or "No reliable external match was recorded.",
            }
        )

    if not issues:
        issues.append(
            {
                "reference_id": None,
                "citation_or_reference": "Overall submission",
                "issue": "No unresolved reference issues were recorded after supervisor review.",
                "evidence": "The feedback is based on the stored review outcome and verification records.",
            }
        )
    return issues


def _revision_suggestions(decision_type: str, issues: list[dict], decision_comments: str) -> list[str]:
    suggestions = [
        "Review the supervisor comments before revising the thesis draft.",
        "Check each flagged reference against the original source, DOI landing page, or library database.",
    ]
    if any(issue["reference_id"] for issue in issues):
        suggestions.append("Correct missing, incomplete, or mismatched bibliography metadata before resubmission.")
        suggestions.append("Make sure in-text citations and bibliography entries refer to the same source.")
    if decision_type == "revision_required":
        suggestions.append("Upload a revised thesis version after addressing the flagged references.")
    if decision_type == "reject":
        suggestions.append("Discuss the decision and next steps with your supervisor or programme coordinator.")
    if decision_type == "approve":
        suggestions.append("Keep the reviewed version and supporting source records for auditability.")
    if decision_comments:
        suggestions.append(f"Supervisor note: {decision_comments}")
    return suggestions


def _summary(title: str, decision_status: str, decision_comments: str) -> str:
    status_text = decision_status.replace("_", " ")
    summary = (
        f"Feedback for '{title}' is based on supervisor review plus stored citation and reference evidence. "
        f"Current decision status: {status_text}. "
        "Automated checks are used to support review and do not replace academic judgement."
    )
    if decision_comments:
        summary += f" Supervisor comment: {decision_comments}"
    return summary
