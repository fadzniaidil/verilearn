"""Resource authorization: which principal may touch which submission.

Authentication answers "who is this?"; this module answers "may they see or
change this record?". Both are needed, and authentication alone is the more
dangerous half-measure: a route that only requires a session lets any signed-in
student read any other student's thesis analysis by id.

The rules follow the roles already defined in AGENTS.md:

- a student reaches only their own submissions;
- a supervisor reaches the submissions of the students assigned to them. The
  main supervisor decides; a co-supervisor reads the same evidence and
  comments, but cannot record a decision or re-run analysis;
- an examiner reaches submissions that have been routed for review, because
  their role begins at routing;
- coordinators and admins are deliberately excluded from thesis content. They
  administer the system; they do not read student drafts. `second_brain/access.py`
  already took this position for the knowledge graph and it is applied
  consistently here.

Callers should treat a denial as "not found" rather than "forbidden" wherever an
id is guessable, so a probe cannot confirm that a submission exists.
"""

from psycopg import Connection

from app.schemas.auth import AuthUser

# Roles permitted to record an academic decision. AGENTS.md: "Only supervisors
# (or explicitly authorized expert roles) record academic decisions." Admin,
# examiner, and coordinator views must never become autonomous decision paths.
DECISION_ROLES = frozenset({"supervisor"})

# Roles that may read a thesis draft and its analysis.
THESIS_READER_ROLES = frozenset({"student", "supervisor", "examiner"})


def can_view_submission(connection: Connection, user: AuthUser, submission_id: str) -> bool:
    """Read access to a submission and everything derived from it."""
    if user.role == "student":
        return _exists(
            connection,
            "SELECT 1 FROM submissions WHERE id = %s AND student_id = %s",
            (submission_id, user.id),
        )
    if user.role == "supervisor":
        # Main or co: both may read. `submissions.supervisor_id` is the main
        # supervisor stamped at creation, and the assignment join picks up
        # co-supervisors, who advise on the same draft.
        return _exists(
            connection,
            """
            SELECT 1 FROM submissions s
            WHERE s.id = %s
              AND (
                s.supervisor_id = %s
                OR EXISTS (
                  SELECT 1 FROM student_supervisor_assignments a
                  WHERE a.student_id = s.student_id
                    AND a.supervisor_id = %s
                    AND a.is_active
                )
              )
            """,
            (submission_id, user.id, user.id),
        )
    if user.role == "examiner":
        # An examiner's remit starts when a draft is routed for review.
        return _exists(
            connection,
            "SELECT 1 FROM review_queue_items WHERE submission_id = %s LIMIT 1",
            (submission_id,),
        )
    return False


def can_modify_submission(connection: Connection, user: AuthUser, submission_id: str) -> bool:
    """Upload a version, or run analysis on it.

    Narrower than reading: the student owns the draft, and the supervisor may
    run checks on the drafts they are responsible for. An examiner reads
    evidence and does not regenerate it.
    """
    if user.role == "student":
        return can_view_submission(connection, user, submission_id)
    if user.role == "supervisor":
        # The main supervisor only. A co-supervisor advises; re-running analysis
        # rewrites the evidence the deciding supervisor is reading.
        return is_main_supervisor_for_submission(connection, user, submission_id)
    return False


def can_upload_version(connection: Connection, user: AuthUser, submission_id: str) -> bool:
    """Only the owning student adds a version - a draft is the student's work."""
    if user.role != "student":
        return False
    return can_view_submission(connection, user, submission_id)


def can_view_student(connection: Connection, user: AuthUser, student_id: str) -> bool:
    """A student's own records, or those of a student assigned to this supervisor."""
    if user.role == "student":
        return user.id == student_id
    if user.role == "supervisor":
        return _exists(
            connection,
            """
            SELECT 1 FROM student_supervisor_assignments
            WHERE student_id = %s AND supervisor_id = %s AND is_active
            """,
            (student_id, user.id),
        )
    return False


def can_view_supervisor(user: AuthUser, supervisor_id: str) -> bool:
    """A supervisor's own workload only.

    Not an admin-readable surface: the dashboard carries per-student decision
    history, and cross-supervisor visibility is an institutional policy question
    that has not been decided.
    """
    return user.role == "supervisor" and user.id == supervisor_id


def is_main_supervisor_for_submission(
    connection: Connection,
    user: AuthUser,
    submission_id: str,
) -> bool:
    """Does this user hold academic authority over the submission?

    The main supervisor is the one stamped onto the submission when it was
    created, not the one who happens to be main today. Reassigning a student
    must not retroactively move responsibility for drafts already decided.
    """
    if user.role != "supervisor":
        return False
    return _exists(
        connection,
        "SELECT 1 FROM submissions WHERE id = %s AND supervisor_id = %s",
        (submission_id, user.id),
    )


def can_review_queue_item(connection: Connection, user: AuthUser, review_queue_item_id: str) -> bool:
    """Read a queue item. Main supervisor, co-supervisor, or examiner."""
    if user.role == "supervisor":
        return _exists(
            connection,
            """
            SELECT 1 FROM review_queue_items rqi
            JOIN submissions s ON s.id = rqi.submission_id
            WHERE rqi.id = %s
              AND (
                s.supervisor_id = %s
                OR EXISTS (
                  SELECT 1 FROM student_supervisor_assignments a
                  WHERE a.student_id = s.student_id
                    AND a.supervisor_id = %s
                    AND a.is_active
                )
              )
            """,
            (review_queue_item_id, user.id, user.id),
        )
    if user.role == "examiner":
        return _exists(
            connection,
            "SELECT 1 FROM review_queue_items WHERE id = %s",
            (review_queue_item_id,),
        )
    return False


def can_decide_review_queue_item(
    connection: Connection,
    user: AuthUser,
    review_queue_item_id: str,
) -> bool:
    """Record a decision, or override a rubric score, on a queue item.

    Only the main supervisor. A co-supervisor reads the same evidence and leaves
    comments, but the academic decision has one owner - otherwise two people can
    reach opposite conclusions on the same draft and the first to click wins.
    """
    if user.role not in DECISION_ROLES:
        return False
    return _exists(
        connection,
        """
        SELECT 1 FROM review_queue_items rqi
        JOIN submissions s ON s.id = rqi.submission_id
        WHERE rqi.id = %s AND s.supervisor_id = %s
        """,
        (review_queue_item_id, user.id),
    )


def supervisor_role_for_submission(
    connection: Connection,
    user: AuthUser,
    submission_id: str,
) -> str | None:
    """'main', 'co', or None - how this supervisor relates to the submission.

    Used to label a queue item for the person reading it, so an adviser is never
    shown decision controls they cannot use.
    """
    if user.role != "supervisor":
        return None
    if is_main_supervisor_for_submission(connection, user, submission_id):
        return "main"
    is_co = _exists(
        connection,
        """
        SELECT 1 FROM submissions s
        JOIN student_supervisor_assignments a ON a.student_id = s.student_id
        WHERE s.id = %s AND a.supervisor_id = %s AND a.is_active
        """,
        (submission_id, user.id),
    )
    return "co" if is_co else None


def _exists(connection: Connection, query: str, params: tuple) -> bool:
    return connection.execute(query, params).fetchone() is not None
