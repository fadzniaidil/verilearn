from datetime import datetime

from pydantic import BaseModel


class AssignedSupervisorDetail(BaseModel):
    assignment_id: str
    supervisor_id: str
    supervisor_username: str
    supervisor_name: str
    supervisor_email: str
    # 'main' decides on this student's submissions; 'co' advises.
    role: str
    assigned_at: datetime


class AssignedSupervisorList(BaseModel):
    student_id: str
    supervisors: list[AssignedSupervisorDetail]
