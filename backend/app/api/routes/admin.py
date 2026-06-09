from fastapi import APIRouter, Depends, HTTPException, status
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.admin import (
    StudentSupervisorAssignmentCreate,
    StudentSupervisorAssignmentDetail,
)
from app.services.admin import (
    assign_student_to_supervisor,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post(
    "/student-supervisor-assignments",
    response_model=StudentSupervisorAssignmentDetail,
    status_code=status.HTTP_201_CREATED,
)
async def post_student_supervisor_assignment(
    payload: StudentSupervisorAssignmentCreate,
    connection: Connection = Depends(get_connection),
) -> StudentSupervisorAssignmentDetail:
    try:
        return assign_student_to_supervisor(connection, payload)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Student or supervisor user not found",
        ) from exc
