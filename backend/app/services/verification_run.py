"""Stage 02 of the AI Learning Cycle, run as one step.

The pieces below already existed as separate endpoints, which left a student
guessing which of five buttons to press and in what order. This composes them
into the single action the cycle diagram promises: parse the draft, verify its
references against Crossref, ask the model whether the unconfirmed ones look
fabricated, analyse claims against ingested papers, then score and route.

Every stage still writes its own records, so the audit trail is unchanged — this
adds an ordering, not a new source of truth. A stage that fails does not abort
the run: its error is reported and the submission is routed to human review,
because a verification step that vanishes silently is worse than one that
visibly could not run.
"""

import logging
import json
from dataclasses import dataclass, field
from uuid import uuid4

from psycopg import Connection

from app.schemas.analysis import ParsedDocumentDetail, ReferenceVerificationBatch
from app.schemas.claims import ClaimAnalysisRunDetail
from app.schemas.scoring import ScoringResult
from app.schemas.verification import HallucinationSummary, VerificationRunResult
from app.services.ai_settings import load_runtime_ai_config
from app.services.claims import analyze_claims
from app.services.parsing import analyze_submission, reload_parsed_document
from app.services.references import (
    assess_unverified_references,
    verify_references_for_submission,
)
from app.services.scoring import (
    CurrentVersionNotAnalyzedError,
    NoReferencesToScoreError,
    score_and_route_submission,
)


logger = logging.getLogger("verilearn.verification_run")


def _record_failure(run: "VerificationRun", stage: str, note: str, exc: Exception) -> None:
    """Report a stage failure to the student and the full traceback to the log.

    The note a student reads names the stage and stays free of internals; the
    traceback goes to the server log. Reporting only `type(exc).__name__` — a
    bare "KeyError" with no location — is what made an earlier scoring bug hard
    to diagnose, so the diagnosable half is always written somewhere.
    """
    logger.exception("Verification stage %r failed for submission %s", stage, run.submission_id)
    run.stages_failed.append(stage)
    run.notes.append(f"{note} ({type(exc).__name__}).")


@dataclass
class VerificationRun:
    submission_id: str
    parsed_document: ParsedDocumentDetail | None = None
    reference_verifications: ReferenceVerificationBatch | None = None
    plausibility: ReferenceVerificationBatch | None = None
    claim_analysis: ClaimAnalysisRunDetail | None = None
    scoring: ScoringResult | None = None
    stages_failed: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def run_ai_verification(
    connection: Connection,
    submission_id: str,
    *,
    actor_user_id: str | None = None,
) -> VerificationRun:
    run = VerificationRun(submission_id=submission_id)

    # Parsing is the only hard prerequisite: without extracted references and
    # claims there is nothing for the later stages to judge.
    run.parsed_document = analyze_submission(connection, submission_id, actor_user_id=actor_user_id)

    if run.parsed_document.reference_count == 0:
        run.notes.append(
            "No bibliography entries were extracted, so reference checks were skipped."
        )
    else:
        try:
            run.reference_verifications = verify_references_for_submission(
                connection, submission_id, actor_user_id=actor_user_id
            )
        except Exception as exc:
            _record_failure(
                run, "reference_verification", "Reference verification could not run", exc
            )

        if run.reference_verifications is not None:
            unconfirmed = sum(
                1
                for item in run.reference_verifications.verifications
                if item.status != "verified"
            )
            config = load_runtime_ai_config(connection)
            if unconfirmed and not config.is_ready:
                # Never let an unconfigured provider read as "nothing was wrong".
                run.stages_failed.append("reference_plausibility")
                run.notes.append(
                    f"{unconfirmed} reference(s) could not be confirmed against Crossref and "
                    "were NOT checked for fabrication, because AI verification is turned off. "
                    "A supervisor must check these sources manually."
                )
            try:
                run.plausibility = assess_unverified_references(
                    connection, submission_id, actor_user_id=actor_user_id
                )
                if run.plausibility.verifications:
                    flagged = sum(
                        1
                        for item in run.plausibility.verifications
                        if item.status == "likely_fabricated"
                    )
                    run.notes.append(
                        f"{len(run.plausibility.verifications)} unconfirmed reference(s) assessed "
                        f"for fabrication; {flagged} flagged for supervisor review."
                    )
            except Exception as exc:
                _record_failure(
                    run, "reference_plausibility", "The fabrication check could not run", exc
                )

    try:
        run.claim_analysis = analyze_claims(connection, submission_id, actor_user_id=actor_user_id)
    except Exception as exc:
        _record_failure(run, "claim_analysis", "Claim analysis could not run", exc)

    try:
        run.scoring = score_and_route_submission(
            connection, submission_id, actor_user_id=actor_user_id
        )
    except NoReferencesToScoreError:
        run.stages_failed.append("scoring")
        run.notes.append(
            "Scoring was skipped because no verifiable references were found. "
            "A supervisor should review this draft manually."
        )
    except CurrentVersionNotAnalyzedError:
        # Analysis runs first in this same function, so reaching here means the
        # current version could not be parsed at all. Say that, rather than
        # scoring an older version and calling it the current standing.
        run.stages_failed.append("scoring")
        run.notes.append(
            "Scoring was skipped because the current thesis version could not be analysed. "
            "A supervisor should review this draft manually."
        )
    except Exception as exc:
        _record_failure(run, "scoring", "Scoring and routing could not run", exc)

    if run.scoring is None:
        # A parse with no usable references cannot produce a meaningful rubric
        # score or queue item. It must still be visible as requiring review.
        with connection.transaction():
            routed = connection.execute(
                "UPDATE submissions SET status = 'review_required', updated_at = NOW() "
                "WHERE id = %s AND status NOT IN ('approved', 'rejected', 'revision_required') "
                "RETURNING id",
                (submission_id,),
            ).fetchone()
            if routed is not None:
                connection.execute(
                    """
                    INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
                    VALUES (%s, %s, 'submission', %s, 'unscorable_routed_to_review', %s::jsonb)
                    """,
                    (str(uuid4()), actor_user_id, submission_id,
                     json.dumps({"stages_failed": run.stages_failed})),
                )

    if run.stages_failed:
        run.notes.append(
            "Some automated checks did not complete, so this draft needs supervisor review "
            "regardless of the score shown."
        )

    # Re-read the parsed document last. The copy returned by analyze_submission was
    # taken before any verification ran, so its references carry a null
    # latest_verification and plausibility_assessment even though the rows now
    # exist - a caller trusting this response would show a reviewer a draft with
    # no evidence attached.
    if run.parsed_document is not None:
        try:
            run.parsed_document = reload_parsed_document(connection, run.parsed_document.id)
        except Exception as exc:  # pragma: no cover - a reload failure must not lose the run
            _record_failure(
                run, "parsed_document_reload", "Verification evidence could not be reloaded", exc
            )

    return run


def build_result(run: VerificationRun) -> VerificationRunResult:
    """Flatten a run into the API payload, with the counts both roles read first."""
    plausibility = run.plausibility.verifications if run.plausibility else []
    references = run.parsed_document.references if run.parsed_document else []
    claims = run.claim_analysis.claims if run.claim_analysis else []
    # Read confirmations from the verification batch, not from `parsed_document`:
    # that document was parsed moments ago in this same run, so its references
    # carry no verification rows yet and would always count as zero confirmed.
    crossref = run.reference_verifications.verifications if run.reference_verifications else []

    flagged_claims = sum(
        1
        for claim in claims
        for evidence in claim.evidence
        if (evidence.evidence_json.get("ai_assessment") or {}).get("failure_mode")
        == "possible_ai_hallucination"
    )

    summary = HallucinationSummary(
        references_total=len(references),
        references_confirmed=sum(1 for item in crossref if item.status == "verified"),
        references_assessed_for_fabrication=len(plausibility),
        references_likely_fabricated=sum(
            1 for item in plausibility if item.status == "likely_fabricated"
        ),
        references_indeterminate=sum(
            1 for item in plausibility if item.status == "indeterminate"
        ),
        claims_total=len(claims),
        claims_requiring_review=run.claim_analysis.review_required_count
        if run.claim_analysis
        else 0,
        claims_flagged_possible_hallucination=flagged_claims,
    )

    requires_human_review = bool(
        run.stages_failed
        or summary.references_likely_fabricated
        or summary.claims_flagged_possible_hallucination
        or summary.claims_requiring_review
        or (run.scoring and run.scoring.review_queue_item is not None)
    )

    return VerificationRunResult(
        submission_id=run.submission_id,
        parsed_document=run.parsed_document,
        plausibility_assessments=plausibility,
        claim_analysis=run.claim_analysis,
        scoring=run.scoring,
        summary=summary,
        stages_failed=run.stages_failed,
        notes=run.notes,
        requires_human_review=requires_human_review,
    )
