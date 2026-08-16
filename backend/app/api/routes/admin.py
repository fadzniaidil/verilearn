from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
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
)
from app.schemas.research_library import (
    ResearchLibraryCandidateList,
    ResearchLibraryIngestRequest,
    ResearchLibraryPaper,
    ResearchLibraryPaperList,
    ResearchLibraryContentVersion,
)
from app.services.admin import (
    assign_student_to_supervisor,
)
from app.services.ai_settings import get_ai_settings, test_ai_connection, update_ai_settings
from app.services.second_brain import (
    ingest_crawler_paper,
    get_library_paper,
    list_ingestion_candidates,
    list_library_papers,
    get_content_markdown,
    ingest_research_paper_content,
)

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
    connection: Connection = Depends(get_connection),
) -> StudentSupervisorAssignmentDetail:
    try:
        return assign_student_to_supervisor(connection, payload)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Student or supervisor user not found",
        ) from exc


@router.get("/research-library/candidates", response_model=ResearchLibraryCandidateList)
async def get_research_library_candidates(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ResearchLibraryCandidateList:
    _require_admin(current_user)
    return list_ingestion_candidates(connection)


@router.get("/research-library/papers", response_model=ResearchLibraryPaperList)
async def get_research_library_papers(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ResearchLibraryPaperList:
    _require_admin(current_user)
    return list_library_papers(connection)


@router.post("/research-library/ingest", response_model=ResearchLibraryPaper)
async def post_research_library_ingestion(
    payload: ResearchLibraryIngestRequest,
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ResearchLibraryPaper:
    _require_admin(current_user)
    _validate_mutation_origin(request)
    try:
        paper = ingest_crawler_paper(connection, payload.crawler_paper_id, current_user.id)
        if paper.latest_content is None:
            try:
                ingest_research_paper_content(connection, paper.id, current_user.id)
            except ValueError:
                pass
        return get_library_paper(connection, paper.id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Crawler paper not found") from exc


@router.post(
    "/research-library/papers/{paper_id}/content",
    response_model=ResearchLibraryContentVersion,
    status_code=status.HTTP_201_CREATED,
)
async def post_research_library_content_ingestion(
    paper_id: str,
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ResearchLibraryContentVersion:
    _require_admin(current_user)
    _validate_mutation_origin(request)
    try:
        return ingest_research_paper_content(connection, paper_id, current_user.id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Research library paper not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/research-library/papers/{paper_id}/content/{artifact_id}/markdown")
async def get_research_library_content_markdown(
    paper_id: str,
    artifact_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> Response:
    _require_admin(current_user)
    try:
        content = get_content_markdown(connection, paper_id, artifact_id)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=404, detail="Paper Markdown artifact not found") from exc
    return Response(
        content=content,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="paper-{artifact_id}.md"',
            "X-Content-Type-Options": "nosniff",
        },
    )
