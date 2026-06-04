import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.admin import (
    StudentSupervisorAssignmentCreate,
    StudentSupervisorAssignmentDetail,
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
        assignment_id = _new_id()
        row = connection.execute(
            """
            INSERT INTO student_supervisor_assignments (
              id,
              student_id,
              supervisor_id,
              assigned_by_user_id
            )
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (student_id, supervisor_id) DO UPDATE
            SET is_active = TRUE,
                assigned_by_user_id = EXCLUDED.assigned_by_user_id,
                updated_at = NOW()
            RETURNING id
            """,
            (
                assignment_id,
                student["id"],
                supervisor["id"],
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
