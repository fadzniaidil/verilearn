from datetime import datetime

from pydantic import BaseModel, Field


class StudentSupervisorAssignmentCreate(BaseModel):
    student_username: str = Field(min_length=1, max_length=120)
    supervisor_username: str = Field(min_length=1, max_length=120)
    assigned_by_username: str | None = Field(default=None, max_length=120)


class StudentSupervisorAssignmentDetail(BaseModel):
    id: str
    student_id: str
    student_username: str
    student_name: str
    supervisor_id: str
    supervisor_username: str
    supervisor_name: str
    assigned_by_user_id: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
