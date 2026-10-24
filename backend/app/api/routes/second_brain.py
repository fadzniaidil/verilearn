from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from psycopg import Connection

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.review import SecondBrainStagingDetail
from app.schemas.second_brain_ledger import SecondBrainLedger, VaultRun, VaultRunList, VaultRunRequest
from app.services.second_brain.ai_check import check_in_background, check_staged_paper
from app.services.second_brain.ledger import build_ledger
from app.services.second_brain.staging import MAX_PDF_BYTES, StagingError, stage_uploaded_pdf
from app.services.second_brain.vault_cli import (
    VaultRunBusy,
    VaultRunError,
    execute_run,
    get_run,
    list_runs,
    queue_run,
)

router = APIRouter(prefix="/second-brain", tags=["second-brain"])

# The vault is shared evidence for every assessment, so managing what enters it
# is a staff task. Vault-wide runs (audit, validate, sync) are further limited
# to admins in services/second_brain/vault_cli.py.
MANAGER_ROLES = frozenset({"admin", "supervisor"})


def _require_manager(user: AuthUser) -> None:
    if user.role not in MANAGER_ROLES:
        raise HTTPException(status_code=403, detail="Second Brain management is limited to supervisors and admins.")


@router.get("/papers", response_model=SecondBrainLedger)
async def get_ledger(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SecondBrainLedger:
    _require_manager(current_user)
    return build_ledger(connection)


@router.post("/uploads", response_model=SecondBrainStagingDetail, status_code=201)
async def post_upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    doi: str | None = Form(None),
    year: int | None = Form(None),
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SecondBrainStagingDetail:
    """Stage a hand-picked PDF for the vault; the uploader is its human reviewer."""
    _require_manager(current_user)
    # Read one byte past the cap so an oversized file is refused without
    # holding an unbounded body in memory.
    content = await file.read(MAX_PDF_BYTES + 1)
    try:
        staged = await stage_uploaded_pdf(
            connection,
            content=content,
            filename=file.filename,
            title=title,
            doi=doi,
            year=year,
            actor_user_id=current_user.id,
        )
    except StagingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    connection.commit()
    if staged["ai_check_status"] == "pending":
        # Advisory second opinion; runs after the response so the upload is not
        # held for the model.
        background_tasks.add_task(check_in_background, staged["id"])
    return SecondBrainStagingDetail(**staged)


@router.post("/staging/{staging_id}/ai-check")
async def post_ai_check(
    staging_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> dict:
    """Re-run the AI metadata check, e.g. after AI verification was switched on."""
    _require_manager(current_user)
    try:
        result = check_staged_paper(connection, staging_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Staged paper not found") from exc
    connection.commit()
    return result


@router.post("/runs", response_model=VaultRun, status_code=202)
async def post_vault_run(
    payload: VaultRunRequest,
    background_tasks: BackgroundTasks,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> VaultRun:
    """Start one of the vault's own commands in the background."""
    _require_manager(current_user)
    try:
        run = queue_run(connection, command=payload.command, user_id=current_user.id, role=current_user.role)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except VaultRunBusy as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except VaultRunError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    # Committed before scheduling: the task opens its own connection and must
    # see the queued row (the same ordering auto-verification relies on).
    connection.commit()
    background_tasks.add_task(execute_run, run["id"])
    return VaultRun(**run)


@router.get("/runs", response_model=VaultRunList)
async def get_vault_runs(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> VaultRunList:
    _require_manager(current_user)
    return VaultRunList(items=[VaultRun(**row) for row in list_runs(connection)])


@router.get("/runs/{run_id}", response_model=VaultRun)
async def get_vault_run(
    run_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> VaultRun:
    _require_manager(current_user)
    run = get_run(connection, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Vault run not found")
    return VaultRun(**run)
