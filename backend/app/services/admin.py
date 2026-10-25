import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.admin import (
    StudentSupervisorAssignmentCreate,
    StudentSupervisorAssignmentDetail,
    StudentSupervisorAssignmentList,
    StudentSupervisorAssignmentUpdate,
)


class AssignmentRuleError(Exception):
    """An assignment change would leave the supervision model incoherent.

    Every case here has a legal sequence of steps that reaches the same end
    state; what is refused is reaching it in one move that leaves a student
    without someone answerable for their work in between. The message names the
    step to take instead, because an admin who is only told "no" will go around
    the API and do it in SQL.
    """


class MainSupervisorConflictError(Exception):
    """A student already has a different active main supervisor.

    Not resolved silently. Demoting the sitting main supervisor moves academic
    authority over a live draft, and that is an administrative act someone has to
    take deliberately: retire the existing assignment first.
    """

    def __init__(self, *, student_username: str, existing_supervisor_username: str) -> None:
        self.student_username = student_username
        self.existing_supervisor_username = existing_supervisor_username
        super().__init__(
            f"{student_username} already has an active main supervisor "
            f"({existing_supervisor_username})."
        )


def _new_id() -> str:
    return str(uuid4())


def _get_user_by_username(connection: Connection, *, username: str, role: str) -> dict:
    row = connection.execute(
        """
        SELECT id, username, name, email, role
        FROM users
        WHERE username = %s AND role = %s
        """,
        (username, role),
    ).fetchone()
    if row is None:
        raise KeyError(f"{role}:{username}")
    return row


def _get_optional_user_by_username(
    connection: Connection,
    *,
    username: str | None,
) -> dict | None:
    if not username:
        return None
    return connection.execute(
        """
        SELECT id, username, name, email, role
        FROM users
        WHERE username = %s
        """,
        (username,),
    ).fetchone()


def assign_student_to_supervisor(
    connection: Connection,
    payload: StudentSupervisorAssignmentCreate,
) -> StudentSupervisorAssignmentDetail:
    student = _get_user_by_username(
        connection,
        username=payload.student_username,
        role="student",
    )
    supervisor = _get_user_by_username(
        connection,
        username=payload.supervisor_username,
        role="supervisor",
    )
    assigned_by = _get_optional_user_by_username(
        connection,
        username=payload.assigned_by_username,
    )

    with connection.transaction():
        sitting_main = _sitting_main_supervisor(
            connection,
            student_id=student["id"],
            supervisor_id=supervisor["id"],
        )
        if payload.role is None:
            role = "co" if sitting_main else "main"
        else:
            role = payload.role
        if role == "main" and sitting_main is not None:
            raise MainSupervisorConflictError(
                student_username=student["username"],
                existing_supervisor_username=sitting_main,
            )

        assignment_id = _new_id()
        row = connection.execute(
            """
            INSERT INTO student_supervisor_assignments (
              id,
              student_id,
              supervisor_id,
              role,
              assigned_by_user_id
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (student_id, supervisor_id) DO UPDATE
            SET is_active = TRUE,
                role = EXCLUDED.role,
                assigned_by_user_id = EXCLUDED.assigned_by_user_id,
                updated_at = NOW()
            RETURNING id
            """,
            (
                assignment_id,
                student["id"],
                supervisor["id"],
                role,
                assigned_by["id"] if assigned_by else None,
            ),
        ).fetchone()
        assignment_id = row["id"]

        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            )
            VALUES (%s, %s, 'student_supervisor_assignment', %s, 'assigned', %s::jsonb)
            """,
            (
                _new_id(),
                assigned_by["id"] if assigned_by else None,
                assignment_id,
                json.dumps(
                    {
                        "student_username": student["username"],
                        "supervisor_username": supervisor["username"],
                        "role": role,
                    }
                ),
            ),
        )

    return get_assignment(connection, assignment_id)


def get_assignment(
    connection: Connection,
    assignment_id: str,
) -> StudentSupervisorAssignmentDetail:
    row = connection.execute(
        """
        SELECT
          a.id,
          a.student_id,
          student.username AS student_username,
          student.name AS student_name,
          a.supervisor_id,
          supervisor.username AS supervisor_username,
          supervisor.name AS supervisor_name,
          a.role,
          a.assigned_by_user_id,
          a.is_active,
          a.created_at,
          a.updated_at
        FROM student_supervisor_assignments a
        JOIN users student ON student.id = a.student_id
        JOIN users supervisor ON supervisor.id = a.supervisor_id
        WHERE a.id = %s
        """,
        (assignment_id,),
    ).fetchone()
    if row is None:
        raise KeyError(assignment_id)
    return StudentSupervisorAssignmentDetail(**row)



def _sitting_main_supervisor(
    connection: Connection,
    *,
    student_id: str,
    supervisor_id: str,
) -> str | None:
    """Username of the student's active main supervisor, if it is someone else.

    Returns None when the student has no main supervisor, or when the one they
    have is the supervisor being assigned - re-asserting an existing assignment
    is not a conflict.

    The partial unique index enforces the rule at the database; this exists so
    the caller can refuse with a sentence that names who currently holds the
    role, rather than letting a constraint violation surface as a 500.
    """
    row = connection.execute(
        """
        SELECT supervisor.username AS supervisor_username
        FROM student_supervisor_assignments a
        JOIN users supervisor ON supervisor.id = a.supervisor_id
        WHERE a.student_id = %s
          AND a.is_active
          AND a.role = 'main'
          AND a.supervisor_id <> %s
        """,
        (student_id, supervisor_id),
    ).fetchone()
    return row["supervisor_username"] if row else None


def list_assignments_for_student(
    connection: Connection,
    *,
    student_username: str,
) -> StudentSupervisorAssignmentList:
    """Every assignment a student carries, active or retired.

    Retired rows are included deliberately: an assignment is a record of who was
    answerable for a student's work and when, and decisions already taken point
    back through it. This is also the only way an admin learns the assignment ids
    that the update route needs.
    """
    student = _get_user_by_username(connection, username=student_username, role="student")
    rows = connection.execute(
        """
        SELECT a.id
        FROM student_supervisor_assignments a
        WHERE a.student_id = %s
        ORDER BY
          a.is_active DESC,
          CASE a.role WHEN 'main' THEN 0 ELSE 1 END,
          a.created_at ASC
        """,
        (student["id"],),
    ).fetchall()

    return StudentSupervisorAssignmentList(
        student_id=student["id"],
        student_username=student["username"],
        assignments=[get_assignment(connection, row["id"]) for row in rows],
    )


def update_assignment(
    connection: Connection,
    assignment_id: str,
    payload: StudentSupervisorAssignmentUpdate,
    *,
    actor_user_id: str | None,
) -> StudentSupervisorAssignmentDetail:
    """Promote, demote, retire, or restore one assignment.

    The invariant this protects is the one the partial unique index states: a
    student with any active assignment has exactly one active main supervisor.
    Three moves would break it, and each is refused with the step that works:

    - demoting the sitting main to co on its own would leave nobody able to
      decide. Promote another supervisor instead; that demotes this one in the
      same transaction.
    - retiring the main while co-supervisors remain would leave advisers with no
      decider. Promote one of them first.

    Asking for `main` here is never refused as a conflict, unlike the create
    route: naming the role in a PATCH is an unambiguous request for this
    supervisor to hold it, so the incumbent is demoted rather than the caller
    being told to try again. The create route has to be stricter because its
    role can be omitted, and a default must not move authority.

    Promotion is the one move that touches two rows. The sitting main is demoted
    first and the new one promoted second, because the unique index is checked
    per statement - the reverse order is a constraint violation even though the
    end state is legal.
    """
    current = connection.execute(
        """
        SELECT a.id, a.student_id, a.supervisor_id, a.role, a.is_active,
               student.username AS student_username,
               supervisor.username AS supervisor_username
        FROM student_supervisor_assignments a
        JOIN users student ON student.id = a.student_id
        JOIN users supervisor ON supervisor.id = a.supervisor_id
        WHERE a.id = %s
        """,
        (assignment_id,),
    ).fetchone()
    if current is None:
        raise KeyError(assignment_id)

    role = payload.role if payload.role is not None else current["role"]
    is_active = payload.is_active if payload.is_active is not None else current["is_active"]

    with connection.transaction():
        sitting_main = connection.execute(
            """
            SELECT a.id, supervisor.username AS supervisor_username
            FROM student_supervisor_assignments a
            JOIN users supervisor ON supervisor.id = a.supervisor_id
            WHERE a.student_id = %s
              AND a.is_active
              AND a.role = 'main'
              AND a.id <> %s
            """,
            (current["student_id"], assignment_id),
        ).fetchone()

        holds_authority = current["is_active"] and current["role"] == "main"

        if holds_authority and is_active and role == "co":
            raise AssignmentRuleError(
                f"{current['supervisor_username']} is the main supervisor for "
                f"{current['student_username']}. Promote another supervisor to main "
                "instead - that demotes this one in the same step."
            )

        if holds_authority and not is_active:
            remaining = connection.execute(
                """
                SELECT supervisor.username AS supervisor_username
                FROM student_supervisor_assignments a
                JOIN users supervisor ON supervisor.id = a.supervisor_id
                WHERE a.student_id = %s AND a.is_active AND a.id <> %s
                LIMIT 1
                """,
                (current["student_id"], assignment_id),
            ).fetchone()
            if remaining is not None:
                raise AssignmentRuleError(
                    f"{current['student_username']} still has other active supervisors, "
                    f"including {remaining['supervisor_username']}. Promote one of them to "
                    "main before retiring this assignment, so the student is never left "
                    "without a supervisor who can decide."
                )

        demoted_id = None
        if role == "main" and is_active and sitting_main is not None:
            # Deliberate, not silent: the caller asked for this supervisor to
            # hold authority, and a student can only have one. The demotion is
            # recorded as its own audit event below.
            demoted_id = sitting_main["id"]
            connection.execute(
                """
                UPDATE student_supervisor_assignments
                SET role = 'co', updated_at = NOW()
                WHERE id = %s
                """,
                (demoted_id,),
            )

        connection.execute(
            """
            UPDATE student_supervisor_assignments
            SET role = %s, is_active = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (role, is_active, assignment_id),
        )

        if demoted_id is not None:
            _insert_assignment_audit_event(
                connection,
                actor_user_id=actor_user_id,
                assignment_id=demoted_id,
                action="demoted",
                details={
                    "student_username": current["student_username"],
                    "supervisor_username": sitting_main["supervisor_username"],
                    "from_role": "main",
                    "to_role": "co",
                    "reason": "another supervisor was promoted to main",
                },
            )

        _insert_assignment_audit_event(
            connection,
            actor_user_id=actor_user_id,
            assignment_id=assignment_id,
            action="updated",
            details={
                "student_username": current["student_username"],
                "supervisor_username": current["supervisor_username"],
                "from_role": current["role"],
                "to_role": role,
                "from_is_active": current["is_active"],
                "to_is_active": is_active,
            },
        )

    return get_assignment(connection, assignment_id)


def _insert_assignment_audit_event(
    connection: Connection,
    *,
    actor_user_id: str | None,
    assignment_id: str,
    action: str,
    details: dict,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_events (
          id, actor_user_id, entity_type, entity_id, action, details_json
        )
        VALUES (%s, %s, 'student_supervisor_assignment', %s, %s, %s::jsonb)
        """,
        (_new_id(), actor_user_id, assignment_id, action, json.dumps(details)),
    )
