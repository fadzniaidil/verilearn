from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.feedback import StudentFeedbackList
from app.schemas.students import AssignedSupervisorList
from app.schemas.submissions import SubmissionList
from app.services.feedback import get_student_feedback
from app.services.students import get_assigned_supervisors
from app.services.submissions import list_submissions_for_student

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/{student_id}/feedback", response_model=StudentFeedbackList)
async def get_feedback(
    student_id: str,
    connection: Connection = Depends(get_connection),
) -> StudentFeedbackList:
    try:
        return get_student_feedback(connection, student_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student not found") from exc


@router.get("/{student_id}/submissions", response_model=SubmissionList)
async def get_submissions(
    student_id: str,
    connection: Connection = Depends(get_connection),
) -> SubmissionList:
    try:
        return list_submissions_for_student(connection, student_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student not found") from exc


@router.get("/{student_id}/supervisors", response_model=AssignedSupervisorList)
async def get_supervisors(
    student_id: str,
    connection: Connection = Depends(get_connection),
) -> AssignedSupervisorList:
    try:
        return get_assigned_supervisors(connection, student_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student not found") from exc
