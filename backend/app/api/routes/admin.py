from fastapi import APIRouter, Depends, HTTPException, Request, status
from psycopg import Connection

from app.db.connection import get_connection
from app.api.dependencies import get_current_user
from app.core.config import settings
from app.schemas.auth import AuthUser
from app.schemas.admin import (
    AIProviderSettingsDetail,
    AIProviderSettingsUpdate,
    AIProviderTestResult,
    StudentSupervisorAssignmentCreate,
    StudentSupervisorAssignmentDetail,
    StudentSupervisorAssignmentList,
    StudentSupervisorAssignmentUpdate,
)
from app.services.admin import (
    AssignmentRuleError,
    MainSupervisorConflictError,
    assign_student_to_supervisor,
    list_assignments_for_student,
    update_assignment,
)
from app.services.ai_settings import get_ai_settings, test_ai_connection, update_ai_settings

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/ai-settings", response_model=AIProviderSettingsDetail)
async def get_admin_ai_settings(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> AIProviderSettingsDetail:
    _require_admin(current_user)
    return get_ai_settings(connection)


@router.put("/ai-settings", response_model=AIProviderSettingsDetail)
async def put_admin_ai_settings(
    payload: AIProviderSettingsUpdate,
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> AIProviderSettingsDetail:
    _require_admin(current_user)
    _validate_mutation_origin(request)
    try:
        return update_ai_settings(connection, payload, current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/ai-settings/test", response_model=AIProviderTestResult)
async def post_admin_ai_settings_test(
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> AIProviderTestResult:
    _require_admin(current_user)
    _validate_mutation_origin(request)
    return test_ai_connection(connection)


def _require_admin(user: AuthUser) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")


def _validate_mutation_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin not in settings.cors_origins:
        raise HTTPException(status_code=403, detail="Untrusted request origin")


@router.post(
    "/student-supervisor-assignments",
    response_model=StudentSupervisorAssignmentDetail,
    status_code=status.HTTP_201_CREATED,
)
async def post_student_supervisor_assignment(
    payload: StudentSupervisorAssignmentCreate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> StudentSupervisorAssignmentDetail:
    # Assignment decides who may read a student's thesis, so it is the hinge every
    # other access rule turns on. The other admin routes were already guarded;
    # this one was not.
    _require_admin(current_user)
    try:
        return assign_student_to_supervisor(connection, payload)
    except MainSupervisorConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Student or supervisor user not found",
        ) from exc


@router.get(
    "/student-supervisor-assignments",
    response_model=StudentSupervisorAssignmentList,
)
async def get_student_supervisor_assignments(
    student_username: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> StudentSupervisorAssignmentList:
    """Every assignment a student carries, retired ones included.

    Scoped to one student rather than listing all assignments: this is the
    administrative view of who is answerable for one person's work, not a roster
    of the whole cohort.
    """
    _require_admin(current_user)
    try:
        return list_assignments_for_student(connection, student_username=student_username)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Student user not found") from exc


@router.patch(
    "/student-supervisor-assignments/{assignment_id}",
    response_model=StudentSupervisorAssignmentDetail,
)
async def patch_student_supervisor_assignment(
    assignment_id: str,
    payload: StudentSupervisorAssignmentUpdate,
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> StudentSupervisorAssignmentDetail:
    """Promote, demote, retire, or restore one assignment.

    Promoting a co-supervisor to main demotes the sitting main in the same
    transaction - that is the supported way to move academic authority, and it is
    why demoting the main on its own is refused. Retiring an assignment never
    deletes it: decisions already recorded point back through it.
    """
    _require_admin(current_user)
    _validate_mutation_origin(request)
    try:
        return update_assignment(
            connection,
            assignment_id,
            payload,
            actor_user_id=current_user.id,
        )
    except AssignmentRuleError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Assignment not found") from exc
