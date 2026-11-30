"""Run the Claude hallucination check automatically when a version is uploaded.

A student used to upload a draft and then have to know that a separate button
existed to have it checked. A draft nobody checked looks exactly like a clean
one from the supervisor's seat, which is the confusion this product exists to
remove, so the check now fires on upload.

It runs in the background rather than inside the upload request. The run takes
twenty to thirty seconds because it calls the Claude CLI per unconfirmed
reference, and blocking the upload on that would mean a slow or unavailable
model makes the *upload* look broken. The version instead carries its own
verification state, so "still checking" and "checked, nothing found" are
different things on screen.

The background task owns its own database connection: the request-scoped one is
closed as soon as the upload response is sent, and reusing it here would fail
once the student's browser had the file.

A failed run routes the submission to supervisor review, because an unchecked
draft must never be mistaken for a clean one. That is the same rule
`verification_run.py` already applies per stage; this adds it for the case where
the run could not start at all.
"""

import asyncio
import logging

import psycopg
from psycopg.rows import dict_row

from app.core.config import settings
from app.services.references.submission_crawler import crawl_unmatched_references
from app.services.verification_run import run_ai_verification

logger = logging.getLogger("verilearn.auto_verification")


def mark_queued(connection, *, version_id: str) -> None:
    """Record the intent to check, inside the upload's own transaction.

    Written before the background task starts so that a student who reloads
    immediately sees "queued" rather than "not started" - the latter would read
    as "nobody is going to check this".
    """
    connection.execute(
        """
        UPDATE thesis_versions
        SET verification_state = 'queued',
            verification_started_at = NULL,
            verification_finished_at = NULL,
            verification_error = NULL
        WHERE id = %s
        """,
        (version_id,),
    )


def run_verification_in_background(submission_id: str, version_id: str) -> None:
    """Parse, check references against Crossref, ask Claude, analyse claims, route.

    Never raises. This runs detached from any request, so an exception escaping
    here would reach a background worker nobody is watching and leave the
    version stuck on 'running' forever. Every failure path ends with a state
    written to the row.
    """
    try:
        with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
            _set_state(connection, version_id=version_id, state="running")
            connection.commit()

            try:
                result = run_ai_verification(connection, submission_id)
            except Exception as exc:  # noqa: BLE001 - deliberately broad, see docstring
                logger.exception(
                    "Automatic verification failed for submission %s version %s",
                    submission_id,
                    version_id,
                )
                connection.rollback()
                _set_state(
                    connection,
                    version_id=version_id,
                    state="failed",
                    error=(
                        "The automated check could not complete "
                        f"({type(exc).__name__}). This draft has not been verified."
                    ),
                )
                _route_unverified_to_review(connection, submission_id=submission_id)
                connection.commit()
                return

            # Crossref remains the verifier. This public-source crawl only
            # prepares evidence candidates for unresolved references, which a
            # supervisor may inspect before adding anything to project research.
            try:
                candidate_count = asyncio.run(crawl_unmatched_references(connection, submission_id))
                if candidate_count:
                    connection.commit()
            except Exception:  # crawler failure must not erase the core run
                logger.exception("Reference candidate crawl failed for submission %s", submission_id)

            # A run that finished with failed stages is not a clean result. The
            # stage errors are already recorded against the submission; this
            # carries the fact to the version so the student's screen can say
            # which checks did not run.
            error = None
            if result.stages_failed:
                error = (
                    "Some checks could not run: "
                    + ", ".join(result.stages_failed)
                    + ". This draft was sent for supervisor review."
                )
            _set_state(
                connection,
                version_id=version_id,
                state="complete",
                error=error,
            )
            connection.commit()
    except Exception:  # noqa: BLE001
        # Could not even reach the database. Nothing can be written about the
        # run, so the log is the only record - and the version stays 'queued',
        # which is at least not a false "complete".
        logger.exception(
            "Automatic verification could not start for submission %s version %s",
            submission_id,
            version_id,
        )


def recover_interrupted_runs() -> None:
    """Fail any run left mid-flight by a backend restart.

    A background task lives in this process. If the process dies the row stays
    'running' and the student is shown a spinner that will never resolve, which
    is worse than being told the check did not finish: one invites waiting, the
    other invites retrying.
    """
    try:
        with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
            rows = connection.execute(
                """
                UPDATE thesis_versions
                SET verification_state = 'failed',
                    verification_finished_at = NOW(),
                    verification_error =
                      'The check was interrupted when the server restarted. Run it again.'
                WHERE verification_state IN ('queued', 'running')
                RETURNING id
                """
            ).fetchall()
            connection.commit()
            if rows:
                logger.warning(
                    "Marked %d interrupted verification run(s) as failed on startup",
                    len(rows),
                )
    except Exception:  # noqa: BLE001
        logger.exception("Could not recover interrupted verification runs")


def _set_state(connection, *, version_id: str, state: str, error: str | None = None) -> None:
    connection.execute(
        """
        UPDATE thesis_versions
        SET verification_state = %s,
            verification_error = %s,
            verification_started_at =
              CASE WHEN %s = 'running' THEN NOW() ELSE verification_started_at END,
            verification_finished_at =
              CASE WHEN %s IN ('complete', 'failed') THEN NOW() ELSE NULL END
        WHERE id = %s
        """,
        (state, error, state, state, version_id),
    )


def _route_unverified_to_review(connection, *, submission_id: str) -> None:
    """A draft nobody could check is review-worthy, not clean.

    Deliberately does not fabricate a rubric score or risk assessment: there is
    nothing to score, and inventing one would put a number on a check that never
    happened. The submission status is what carries the signal, and the
    supervisor sees it in their assigned-submissions list.
    """
    connection.execute(
        """
        UPDATE submissions
        SET status = 'review_required', updated_at = NOW()
        WHERE id = %s AND status NOT IN ('approved', 'rejected', 'revision_required')
        """,
        (submission_id,),
    )
