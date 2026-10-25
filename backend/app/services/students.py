from psycopg import Connection

from app.schemas.students import AssignedSupervisorDetail, AssignedSupervisorList


def get_assigned_supervisors(
    connection: Connection,
    student_id: str,
) -> AssignedSupervisorList:
    exists = connection.execute(
        "SELECT 1 FROM users WHERE id = %s AND role = 'student'",
        (student_id,),
    ).fetchone()
    if exists is None:
        raise KeyError(student_id)

    rows = connection.execute(
        """
        SELECT
          a.id AS assignment_id,
          supervisor.id AS supervisor_id,
          supervisor.username AS supervisor_username,
          supervisor.name AS supervisor_name,
          supervisor.email AS supervisor_email,
          a.role,
          a.created_at AS assigned_at
        FROM student_supervisor_assignments a
        JOIN users supervisor ON supervisor.id = a.supervisor_id
        WHERE a.student_id = %s
          AND a.is_active = TRUE
        -- Main supervisor first: the student's screen should name the person
        -- who decides before the people who advise.
        ORDER BY CASE a.role WHEN 'main' THEN 0 ELSE 1 END, a.created_at ASC
        """,
        (student_id,),
    ).fetchall()

    return AssignedSupervisorList(
        student_id=student_id,
        supervisors=[AssignedSupervisorDetail(**row) for row in rows],
    )
