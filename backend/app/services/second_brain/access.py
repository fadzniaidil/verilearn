from psycopg import Connection

from app.schemas.auth import AuthUser


def can_view_thesis_graph(
    connection: Connection,
    user: AuthUser,
    submission_id: str,
) -> bool:
    if user.role == "student":
        row = connection.execute(
            "SELECT 1 FROM submissions WHERE id = %s AND student_id = %s",
            (submission_id, user.id),
        ).fetchone()
        return row is not None
    if user.role == "supervisor":
        row = connection.execute(
            "SELECT 1 FROM submissions WHERE id = %s AND supervisor_id = %s",
            (submission_id, user.id),
        ).fetchone()
        return row is not None
    if user.role == "examiner":
        row = connection.execute(
            "SELECT 1 FROM review_queue_items WHERE submission_id = %s LIMIT 1",
            (submission_id,),
        ).fetchone()
        return row is not None
    return False

