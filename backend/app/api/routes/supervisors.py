from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.supervisors import SupervisorDashboard
from app.schemas.evidence_workspace import EvidenceWorkspace
from app.schemas.submissions import SubmissionList
from app.services.supervisors import get_evidence_workspace, get_supervisor_dashboard
from app.services.access import can_view_submission, can_view_supervisor
from app.services.submissions import list_submissions_for_supervisor

router = APIRouter(prefix="/supervisors", tags=["supervisors"])


def _require_supervisor_self(user: AuthUser, supervisor_id: str) -> None:
    """A supervisor's own workload only.

    The dashboard carries per-student decision history, and whether any other
    role should see across supervisors is an institutional policy question that
    has not been decided. Until it is, the answer is no.
    """
    if not can_view_supervisor(user, supervisor_id):
        raise HTTPException(status_code=404, detail="Supervisor not found")


@router.get("/{supervisor_id}/dashboard", response_model=SupervisorDashboard)
async def get_dashboard(
    supervisor_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SupervisorDashboard:
    _require_supervisor_self(current_user, supervisor_id)
    try:
        return get_supervisor_dashboard(connection, supervisor_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Supervisor not found") from exc


@router.get("/{supervisor_id}/submissions", response_model=SubmissionList)
async def get_submissions(
    supervisor_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SubmissionList:
    _require_supervisor_self(current_user, supervisor_id)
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
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> EvidenceWorkspace:
    # The service already filters on the assigned supervisor_id. That is tenancy
    # filtering; this is the authorization it was missing - the route scope must
    # be the caller's own id, not one they chose.
    _require_supervisor_self(current_user, supervisor_id)
    try:
        return get_evidence_workspace(connection, supervisor_id, submission_id)
    except KeyError as exc:
        # The service raises the same KeyError for "not assigned to you" and for
        # "assigned, but the current version has no parse". Only the second is
        # safe to describe: confirming the first would tell a caller that a
        # submission they cannot see exists.
        if can_view_submission(connection, current_user, submission_id):
            raise HTTPException(
                status_code=409,
                detail=(
                    "The current thesis version has not been analysed yet, so there is no "
                    "evidence workspace to show. Run analysis on the current version first."
                ),
            ) from exc
        raise HTTPException(
            status_code=404,
            detail="Assigned submission evidence workspace not found",
        ) from exc
