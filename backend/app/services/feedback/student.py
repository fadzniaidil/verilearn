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
    actor_user_id: str | None = None,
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
          rv.uncertainty_flags,
          ai.status AS plausibility_status,
          ai.match_explanation AS plausibility_explanation,
          ai.uncertainty_flags AS plausibility_flags
        FROM document_references dr
        LEFT JOIN LATERAL (
          SELECT *
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id AND rv.source = 'crossref'
          ORDER BY rv.created_at DESC, rv.id DESC
          LIMIT 1
        ) rv ON TRUE
        LEFT JOIN LATERAL (
          SELECT *
          FROM reference_verifications ai
          WHERE ai.reference_id = dr.id AND ai.source = 'ai_plausibility'
          ORDER BY ai.created_at DESC, ai.id DESC
          LIMIT 1
        ) ai ON TRUE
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
        VALUES (%s, %s, 'student_feedback', %s, 'student_feedback_created', %s::jsonb)
        """,
        (
            _new_id(),
            actor_user_id,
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
    """Turn stored verification evidence into student-facing issues.

    Two sources speak about the same reference and they answer different
    questions. Crossref answers "is this indexed?"; the AI fabrication check
    answers "does this work plausibly exist?". A reference Crossref cannot
    confirm is not thereby fabricated - books, theses, and regional journals
    are routinely unindexed - so the two are reported separately and the AI
    verdict decides how alarming the Crossref miss actually is.
    """
    issues = []
    for reference in references:
        status = reference["verification_status"] or "not_verified"
        flags = reference["uncertainty_flags"] or []
        plausibility = reference.get("plausibility_status")

        if status == "verified" and not flags:
            continue

        # A metadata conflict is concrete and stands on its own: the work was
        # matched, and the student's own record of it disagrees with the match.
        if "doi_conflict" in flags and "publication_year_conflict" in flags:
            issue = "The DOI and publication year conflict with the matched metadata."
        elif "doi_conflict" in flags:
            issue = "The DOI conflicts with the matched metadata."
        elif "publication_year_conflict" in flags:
            issue = "The publication year conflicts with the matched metadata."
        elif status in {"not_found", "uncertain", "lookup_failed"} and plausibility:
            ai_flags = reference.get("plausibility_flags") or []
            if "ai_plausibility_unavailable" in ai_flags:
                plausibility = "unavailable"
            issue = _unconfirmed_reference_issue(status, plausibility)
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
                "evidence": _issue_evidence(reference),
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


def _unconfirmed_reference_issue(crossref_status: str, plausibility: str) -> str:
    """Wording for a reference Crossref could not confirm.

    Three answers, three different things for the student to do. Saying only
    "not matched in Crossref" would describe a fabricated source and a real but
    unindexed one in identical words, which is the distinction the fabrication
    check exists to make.
    """
    if plausibility == "likely_fabricated":
        return (
            "This source could not be found in any index, and an automated check suggests it "
            "may not exist. Confirm you can retrieve the original, or replace it. Your supervisor "
            "has been asked to review this reference."
        )
    if plausibility == "likely_genuine":
        return (
            "Crossref could not confirm this source, but an automated check found the record "
            "consistent with a real work. No action is needed unless your supervisor asks for the "
            "original."
        )
    if plausibility == "indeterminate":
        return (
            "This source is not indexed in Crossref. That is normal for books, theses, and "
            "regional journals, and the automated check could not settle it either way. Be ready "
            "to show where you accessed it."
        )
    if plausibility == "unavailable":
        # Stored as indeterminate plus an ai_plausibility_unavailable flag. A check
        # that did not run must not read as a check that found nothing wrong.
        return (
            "Crossref could not confirm this source, and the automated existence check could not "
            "run, so it has not been checked. Your supervisor will verify it manually."
        )
    if crossref_status == "uncertain":
        return "The reference has a possible match, but confidence is low."
    return "The reference could not be matched in Crossref during review."


def _issue_evidence(reference: dict) -> str:
    """Both sources' own words, so the student sees what was actually recorded."""
    parts = []
    if reference.get("match_explanation"):
        parts.append(str(reference["match_explanation"]))
    if reference.get("plausibility_status"):
        detail = reference.get("plausibility_explanation")
        flags = reference.get("plausibility_flags") or []
        label = (
            "did not run"
            if "ai_plausibility_unavailable" in flags
            else str(reference["plausibility_status"]).replace("_", " ")
        )
        parts.append(f"Automated existence check: {label}." + (f" {detail}" if detail else ""))
    if not parts:
        return "No reliable external match was recorded."
    return " ".join(parts)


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
