from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Response, UploadFile, status
from psycopg import Connection

from app.db.connection import get_connection
from app.api.dependencies import get_current_user
from app.schemas.auth import AuthUser
from app.schemas.analysis import (
    ParsedDocumentDetail,
    ReferenceVerificationBatch,
    SubmissionAnalysis,
)
from app.schemas.scoring import ScoringResult
from app.schemas.claims import ClaimAnalysisRunDetail, SubmissionClaimAnalysis
from app.schemas.submissions import SubmissionCreate, SubmissionDetail
from app.schemas.verification import VerificationRunResult
from app.schemas.second_brain import ThesisKnowledgeGraph
from app.schemas.versions import VersionComparison
from app.schemas.evidence_packet import EvidencePacket
from app.services.parsing import analyze_submission, get_submission_analysis
from app.services.references import verify_references_for_submission
from app.services.references.submission_crawler import crawl_unmatched_references
from app.services.scoring import (
    CurrentVersionNotAnalyzedError,
    NoReferencesToScoreError,
    score_and_route_submission,
)
from app.services.claims import analyze_claims, get_submission_claim_analyses
from app.services.submissions import (
    create_submission,
    create_thesis_version,
    convert_thesis_version_markdown,
    get_submission,
    get_thesis_version_markdown,
)
from app.services.second_brain import get_thesis_knowledge_graph
from app.services.versions import compare_submission_versions
from app.services.review.evidence_packet import build_evidence_packet
from app.services.verification_run import build_result, run_ai_verification
from app.schemas.review import SecondBrainStagingDetail
from app.services.second_brain.ai_check import check_in_background
from app.services.second_brain.staging import StagingError, stage_reference_paper
from app.services.second_brain.access import can_view_thesis_graph
from app.core.config import settings
from app.services.auto_verification import mark_queued, run_verification_in_background
from app.services.access import (
    can_modify_submission,
    can_upload_version,
    can_view_submission,
)


def _require_view(connection: Connection, user: AuthUser, submission_id: str) -> None:
    """404, not 403: a submission id is guessable, and confirming that one exists
    tells an unauthorized caller something they should not learn."""
    if not can_view_submission(connection, user, submission_id):
        raise HTTPException(status_code=404, detail="Submission not found")


def _require_modify(connection: Connection, user: AuthUser, submission_id: str) -> None:
    if not can_modify_submission(connection, user, submission_id):
        raise HTTPException(status_code=404, detail="Submission not found")

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.post("", response_model=SubmissionDetail, status_code=status.HTTP_201_CREATED)
async def post_submission(
    payload: SubmissionCreate,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    # A student may only create their own submission, and the student identity
    # comes from the session rather than the request body - otherwise a caller
    # can file a draft in someone else's name.
    if current_user.role != "student":
        raise HTTPException(
            status_code=403,
            detail="Only a student can create a submission.",
        )
    try:
        return create_submission(connection, payload, student_id=current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{submission_id}", response_model=SubmissionDetail)
async def get_submission_detail(
    submission_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    _require_view(connection, current_user, submission_id)
    try:
        return get_submission(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.get("/{submission_id}/knowledge-graph", response_model=ThesisKnowledgeGraph)
async def get_submission_knowledge_graph(
    submission_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ThesisKnowledgeGraph:
    if not can_view_thesis_graph(connection, current_user, submission_id):
        raise HTTPException(status_code=404, detail="Submission knowledge graph not found")
    try:
        return get_thesis_knowledge_graph(connection, submission_id)
    except KeyError as exc:
        # Access was already established above, so reaching here can only mean the
        # current version has no successful parse. Answering 404 again would be
        # indistinguishable from the authorization 404, leaving the caller unable
        # to tell "you may not see this" from "this has not been analysed yet" -
        # and only one of those is something they can act on. 409 matches how
        # scoring already reports the same state.
        raise HTTPException(
            status_code=409,
            detail=(
                "The current thesis version has not been analysed yet, so there is no "
                "relationship graph to show. Run analysis on the current version first."
            ),
        ) from exc


@router.post("/{submission_id}/versions", response_model=SubmissionDetail)
async def post_thesis_version(
    submission_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    """Upload a version, and start the Claude hallucination check on it.

    The check is scheduled rather than awaited. It calls the Claude CLI per
    unconfirmed reference and takes twenty to thirty seconds, and a student
    should not watch an upload spinner for that long - nor should a slow or
    unavailable model make the upload itself look broken. The version carries
    its own `verification_state`, so the screen can distinguish "still checking"
    from "checked, nothing found".
    """
    # A draft is the student's own work: a supervisor may run checks on it but
    # may not upload a version on the student's behalf.
    if not can_upload_version(connection, current_user, submission_id):
        raise HTTPException(status_code=404, detail="Submission not found")
    try:
        submission = create_thesis_version(connection, submission_id=submission_id, file=file)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    version = submission.versions[-1] if submission.versions else None
    if version is not None and settings.auto_verify_on_upload:
        # Marked queued on this connection so a student who reloads immediately
        # sees that a check is coming, rather than "not started".
        #
        # Committed before the task is scheduled, and that is load-bearing: the
        # background task opens its own connection and updates the same row, so
        # leaving this write uncommitted makes the two connections wait on each
        # other's lock until one times out. The upload would appear to hang.
        mark_queued(connection, version_id=version.id)
        # Committed, and then deliberately no further statement on this
        # connection. The background task opens its own connection and writes to
        # the same rows; any read here would reopen a transaction that stays
        # open until the request teardown, and the task would block on its locks
        # until something timed out. The upload appeared to hang - the request
        # connection sat `idle in transaction` while the task waited on a Lock.
        connection.commit()
        background_tasks.add_task(
            run_verification_in_background,
            submission_id,
            version.id,
        )
        # Reflected in the response without re-reading, so the student's first
        # render already says a check is coming.
        version.verification_state = "queued"

    return submission


@router.get("/{submission_id}/versions/{version_id}/markdown")
async def get_thesis_version_markdown_detail(
    submission_id: str,
    version_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> Response:
    _require_view(connection, current_user, submission_id)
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
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SubmissionDetail:
    _require_modify(connection, current_user, submission_id)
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
    current_user: AuthUser = Depends(get_current_user),
) -> ParsedDocumentDetail:
    _require_modify(connection, current_user, submission_id)
    try:
        return analyze_submission(connection, submission_id, actor_user_id=current_user.id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission or uploaded thesis version not found",
        ) from exc


@router.get("/{submission_id}/analysis", response_model=SubmissionAnalysis)
async def get_submission_analysis_detail(
    submission_id: str,
    connection: Connection = Depends(get_connection),
    current_user: AuthUser = Depends(get_current_user),
) -> SubmissionAnalysis:
    _require_view(connection, current_user, submission_id)
    try:
        return get_submission_analysis(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.post("/{submission_id}/verify-references", response_model=ReferenceVerificationBatch)
async def post_reference_verification(
    submission_id: str,
    connection: Connection = Depends(get_connection),
    current_user: AuthUser = Depends(get_current_user),
) -> ReferenceVerificationBatch:
    _require_modify(connection, current_user, submission_id)
    try:
        return verify_references_for_submission(
            connection, submission_id, actor_user_id=current_user.id
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission analysis with extracted references not found",
        ) from exc


@router.post("/{submission_id}/verify", response_model=VerificationRunResult)
async def post_ai_verification(
    submission_id: str,
    connection: Connection = Depends(get_connection),
    current_user: AuthUser = Depends(get_current_user),
) -> VerificationRunResult:
    _require_modify(connection, current_user, submission_id)
    """Run stage 02 of the cycle end to end.

    Parse, verify references, assess unconfirmed ones for fabrication, analyse
    claims against ingested papers, then score and route. The individual
    endpoints remain available for re-running one stage on its own.
    """
    try:
        result = run_ai_verification(connection, submission_id, actor_user_id=current_user.id)
        await crawl_unmatched_references(connection, submission_id)
        connection.commit()
        return build_result(result)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission with an uploaded current thesis version not found",
        ) from exc


@router.post(
    "/{submission_id}/references/{reference_id}/second-brain",
    response_model=SecondBrainStagingDetail,
)
async def post_second_brain_staging(
    submission_id: str,
    reference_id: str,
    background_tasks: BackgroundTasks,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> SecondBrainStagingDetail:
    """Stage a matched reference's open-access PDF for the Second Brain vault.

    A supervisor's explicit approval is the only way in: the PDF and a manifest
    go to the staging directory, and the vault's own tooling imports them.
    """
    if current_user.role not in {"supervisor", "admin"}:
        raise HTTPException(status_code=403, detail="Only a supervisor can add papers to the Second Brain.")
    _require_view(connection, current_user, submission_id)
    try:
        staged = await stage_reference_paper(
            connection,
            submission_id=submission_id,
            reference_id=reference_id,
            actor_user_id=current_user.id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Crawl suggestion not found") from exc
    except StagingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    connection.commit()
    if staged["ai_check_status"] == "pending":
        background_tasks.add_task(check_in_background, staged["id"])
    return SecondBrainStagingDetail(**staged)


@router.post("/{submission_id}/analyze-claims", response_model=ClaimAnalysisRunDetail)
async def post_claim_analysis(
    submission_id: str,
    connection: Connection = Depends(get_connection),
    current_user: AuthUser = Depends(get_current_user),
) -> ClaimAnalysisRunDetail:
    _require_modify(connection, current_user, submission_id)
    try:
        return analyze_claims(connection, submission_id, actor_user_id=current_user.id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission with a successfully parsed current thesis version not found",
        ) from exc


@router.get("/{submission_id}/claims", response_model=SubmissionClaimAnalysis)
async def get_claim_analysis(
    submission_id: str,
    connection: Connection = Depends(get_connection),
    current_user: AuthUser = Depends(get_current_user),
) -> SubmissionClaimAnalysis:
    _require_view(connection, current_user, submission_id)
    try:
        return get_submission_claim_analyses(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.post("/{submission_id}/score", response_model=ScoringResult)
async def post_submission_score(
    submission_id: str,
    connection: Connection = Depends(get_connection),
    current_user: AuthUser = Depends(get_current_user),
) -> ScoringResult:
    _require_modify(connection, current_user, submission_id)
    try:
        return score_and_route_submission(
            connection, submission_id, actor_user_id=current_user.id
        )
    except CurrentVersionNotAnalyzedError as exc:
        raise HTTPException(
            status_code=409,
            detail=(
                "The current thesis version has not been analyzed yet, so it cannot be scored. "
                "Run analysis on the current version first."
            ),
        ) from exc
    except NoReferencesToScoreError as exc:
        raise HTTPException(
            status_code=409,
            detail=(
                "This thesis version was analyzed but no references were extracted, "
                "so it cannot be scored. Review the parsing output before scoring."
            ),
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission or analysis not found",
        ) from exc


@router.get("/{submission_id}/version-comparison", response_model=VersionComparison)
async def get_version_comparison(
    submission_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> VersionComparison:
    """What the latest revision changed, and what it did not.

    Derived on read from the version ledger, the stored analyses, and the
    feedback records - nothing is stored, so there is no second copy of this to
    drift from the records the audit trail is built on.
    """
    _require_view(connection, current_user, submission_id)
    try:
        return compare_submission_versions(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Submission not found") from exc


@router.get("/{submission_id}/evidence-packet", response_model=EvidencePacket)
async def get_evidence_packet(
    submission_id: str,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> EvidencePacket:
    """The full record for this submission's current version, in one document.

    Academic judgements get appealed, and an appeal needs the record in a form a
    person can read. This is an export of stored rows only - nothing is
    recomputed, so the packet always shows the evidence the decision was
    actually made on.
    """
    _require_view(connection, current_user, submission_id)
    try:
        return build_evidence_packet(connection, submission_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Submission with an uploaded thesis version not found",
        ) from exc
