from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.feedback import StudentFeedbackList
from app.schemas.students import AssignedSupervisorList
from app.schemas.submissions import SubmissionList
from app.services.feedback import get_student_feedback
from app.services.students import get_assigned_supervisors
from app.services.access import can_view_student
from app.services.submissions import list_submissions_for_student

router = APIRouter(prefix="/students", tags=["students"])


def _require_student_access(connection: Connection, user: AuthUser, student_id: str) -> None:
    """A student's own records, or those of a student this supervisor is assigned.

    404 rather than 403 throughout: user ids appear in URLs the frontend builds,
    and a distinct 403 would confirm which ids are real.
    """
    if not can_view_student(connection, user, student_id):
        raise HTTPException(status_code=404, detail="Student not found")


@router.get("/{student_id}/feedback", response_model=StudentFeedbackList)
async def get_feedback(
    student_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> StudentFeedbackList:
    _require_student_access(connection, current_user, student_id)
    try:
        return get_student_feedback(connection, student_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student not found") from exc


@router.get("/{student_id}/submissions", response_model=SubmissionList)
async def get_submissions(
    student_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SubmissionList:
    _require_student_access(connection, current_user, student_id)
    try:
        return list_submissions_for_student(connection, student_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student not found") from exc


@router.get("/{student_id}/supervisors", response_model=AssignedSupervisorList)
async def get_supervisors(
    student_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> AssignedSupervisorList:
    _require_student_access(connection, current_user, student_id)
    try:
        return get_assigned_supervisors(connection, student_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student not found") from exc
