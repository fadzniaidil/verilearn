from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.analysis import (
    ParsedDocumentDetail,
    ReferenceVerificationBatch,
    SubmissionAnalysis,
)
from app.schemas.scoring import ScoringResult
from app.schemas.submissions import SubmissionCreate, SubmissionDetail
from app.services.parsing import analyze_submission, get_submission_analysis
from app.services.references import verify_references_for_submission
from app.services.scoring import score_and_route_submission
from app.services.submissions import (
    create_submission,
    create_thesis_version,
    convert_thesis_version_markdown,
    get_submission,
    get_thesis_version_markdown,
)

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.post("", response_model=SubmissionDetail, status_code=status.HTTP_201_CREATED)
async def post_submission(
    payload: SubmissionCreate,
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    try:
        return create_submission(connection, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{submission_id}", response_model=SubmissionDetail)
async def get_submission_detail(
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    try:
        return get_submission(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.post("/{submission_id}/versions", response_model=SubmissionDetail)
async def post_thesis_version(
    submission_id: str,
    file: UploadFile = File(...),
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    try:
        return create_thesis_version(connection, submission_id=submission_id, file=file)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.get("/{submission_id}/versions/{version_id}/markdown")
async def get_thesis_version_markdown_detail(
    submission_id: str,
    version_id: str,
    connection: Connection = Depends(get_connection),
) -> Response:
    try:
        submission = get_submission(connection, submission_id)
        if not any(version.id == version_id for version in submission.versions):
            raise KeyError(version_id)
        markdown_text = get_thesis_version_markdown(connection, version_id=version_id)
        return Response(content=markdown_text, media_type="text/markdown")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission version not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{submission_id}/versions/{version_id}/markdown", response_model=SubmissionDetail)
async def post_thesis_version_markdown_conversion(
    submission_id: str,
    version_id: str,
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    try:
        submission = get_submission(connection, submission_id)
        if not any(version.id == version_id for version in submission.versions):
            raise KeyError(version_id)
        return convert_thesis_version_markdown(connection, version_id=version_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission version not found") from exc


@router.post("/{submission_id}/analyze", response_model=ParsedDocumentDetail)
async def post_submission_analysis(
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> ParsedDocumentDetail:
    try:
        return analyze_submission(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission or uploaded thesis version not found",
        ) from exc


@router.get("/{submission_id}/analysis", response_model=SubmissionAnalysis)
async def get_submission_analysis_detail(
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> SubmissionAnalysis:
    try:
        return get_submission_analysis(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.post("/{submission_id}/verify-references", response_model=ReferenceVerificationBatch)
async def post_reference_verification(
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> ReferenceVerificationBatch:
    try:
        return verify_references_for_submission(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission analysis with extracted references not found",
        ) from exc


@router.post("/{submission_id}/crawl-references", response_model=ReferenceVerificationBatch)
async def post_reference_crawler(
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> ReferenceVerificationBatch:
    try:
        return verify_references_for_submission(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission analysis with extracted references not found",
        ) from exc


@router.post("/{submission_id}/score", response_model=ScoringResult)
async def post_submission_score(
    submission_id: str,
    connection: Connection = Depends(get_connection),
) -> ScoringResult:
    try:
        return score_and_route_submission(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission analysis with extracted references not found",
        ) from exc
