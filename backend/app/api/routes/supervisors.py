from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.supervisors import SupervisorDashboard
from app.schemas.evidence_workspace import EvidenceWorkspace
from app.schemas.submissions import SubmissionList
from app.services.supervisors import get_evidence_workspace, get_supervisor_dashboard
from app.services.submissions import list_submissions_for_supervisor

router = APIRouter(prefix="/supervisors", tags=["supervisors"])


@router.get("/{supervisor_id}/dashboard", response_model=SupervisorDashboard)
async def get_dashboard(
    supervisor_id: str,
    connection: Connection = Depends(get_connection),
) -> SupervisorDashboard:
    try:
        return get_supervisor_dashboard(connection, supervisor_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Supervisor not found") from exc


@router.get("/{supervisor_id}/submissions", response_model=SubmissionList)
async def get_submissions(
    supervisor_id: str,
    connection: Connection = Depends(get_connection),
) -> SubmissionList:
    try:
        return list_submissions_for_supervisor(connection, supervisor_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Supervisor not found") from exc


@router.get(
    "/{supervisor_id}/submissions/{submission_id}/evidence-workspace",
    response_model=EvidenceWorkspace,
)
async def get_submission_evidence_workspace(
    supervisor_id: str,
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> EvidenceWorkspace:
    try:
        return get_evidence_workspace(connection, supervisor_id, submission_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Assigned submission evidence workspace not found",
        ) from exc
