"""Human decisions on a shortlist, and staging of the approved papers.

The AI ranked the shortlist; a supervisor decides. Only a candidate a person
approved, with a legal open-access copy, is downloaded - through the same
`%PDF`-checked, size-capped downloader and the same `_write_staged_paper` as
every other path into the vault. Ingestion stays the vault's own
`import-staged`, started by a person.
"""

import asyncio
import json
import logging
from uuid import uuid4

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row

from app.core.config import settings
from app.services.second_brain.ai_check import check_in_background
from app.services.second_brain.staging import StagingError, _download_pdf, _write_staged_paper, get_staged_by_doi

logger = logging.getLogger(__name__)

# A shortlist is a reading list, not a bulk mirror of a publisher.
MAX_DOWNLOADS_PER_JOB = 25
DECIDABLE = ("pending", "approved", "rejected", "skipped_no_oa", "failed")


class CrawlStageError(Exception):
    """A decision or staging request was refused; the message is safe to show."""


def record_decisions(
    connection: Connection, *, job_id: str, approve: list[str], reject: list[str], user_id: str
) -> dict:
    """Approve or reject candidates. Returns counts, including approvals refused for lack of a copy."""
    job = connection.execute("SELECT status FROM paper_crawl_jobs WHERE id = %s", (job_id,)).fetchone()
    if job is None:
        raise KeyError(job_id)
    if job["status"] != "ready":
        raise CrawlStageError("Decisions can be made once the search is ready and not while papers are being staged.")
    if set(approve) & set(reject):
        raise CrawlStageError("A paper cannot be both approved and rejected.")
    counts = {"approved": 0, "rejected": 0, "skipped_no_oa": 0}
    for candidate_id, wanted in [(cid, "approved") for cid in approve] + [(cid, "rejected") for cid in reject]:
        row = connection.execute(
            "SELECT decision, oa_pdf_url FROM paper_crawl_candidates WHERE id = %s AND job_id = %s",
            (candidate_id, job_id),
        ).fetchone()
        if row is None or row["decision"] not in DECIDABLE:
            continue  # unknown, or already staged: a staged paper's decision is history
        decision = wanted
        if wanted == "approved" and not row["oa_pdf_url"]:
            # Approving a paywalled paper would mean fetching it some other way.
            decision = "skipped_no_oa"
        connection.execute(
            """
            UPDATE paper_crawl_candidates
            SET decision = %s, decided_by_user_id = %s, decided_at = NOW(), error = NULL
            WHERE id = %s
            """,
            (decision, user_id, candidate_id),
        )
        counts[decision] += 1
    connection.execute(
        """
        INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
        VALUES (%s, %s, 'paper_crawl_job', %s, 'paper_crawl_decisions', %s::jsonb)
        """,
        (str(uuid4()), user_id, job_id, json.dumps({"approve": approve, "reject": reject, "result": counts})),
    )
    return counts


def queue_staging(connection: Connection, *, job_id: str, user_id: str) -> int:
    """Mark the job as staging and return how many approved papers will be fetched."""
    job = connection.execute("SELECT status FROM paper_crawl_jobs WHERE id = %s", (job_id,)).fetchone()
    if job is None:
        raise KeyError(job_id)
    if job["status"] != "ready":
        raise CrawlStageError("This search is not ready for staging.")
    approved = connection.execute(
        "SELECT count(*) AS n FROM paper_crawl_candidates WHERE job_id = %s AND decision = 'approved'",
        (job_id,),
    ).fetchone()["n"]
    if approved == 0:
        raise CrawlStageError("Approve at least one paper with an open-access copy first.")
    if approved > MAX_DOWNLOADS_PER_JOB:
        raise CrawlStageError(f"Stage at most {MAX_DOWNLOADS_PER_JOB} papers at a time; reject or unselect some.")
    connection.execute("UPDATE paper_crawl_jobs SET status = 'staging' WHERE id = %s", (job_id,))
    connection.execute(
        """
        INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
        VALUES (%s, %s, 'paper_crawl_job', %s, 'paper_crawl_staging_requested', %s::jsonb)
        """,
        (str(uuid4()), user_id, job_id, json.dumps({"approved": approved})),
    )
    return approved


async def execute_staging(job_id: str, user_id: str) -> None:
    """Download and stage every approved candidate. Never raises (background task)."""
    staged_ids: list[str] = []
    try:
        with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
            job = connection.execute("SELECT * FROM paper_crawl_jobs WHERE id = %s", (job_id,)).fetchone()
            if job is None or job["status"] != "staging":
                return
            candidates = connection.execute(
                "SELECT * FROM paper_crawl_candidates WHERE job_id = %s AND decision = 'approved'",
                (job_id,),
            ).fetchall()
            for candidate in candidates:
                staged = await _stage_one(connection, job, candidate, user_id)
                if staged is not None and staged["ai_check_status"] == "pending":
                    staged_ids.append(staged["id"])
                connection.commit()
            connection.execute("UPDATE paper_crawl_jobs SET status = 'ready' WHERE id = %s", (job_id,))
            connection.commit()
    except Exception:  # noqa: BLE001 - detached task; the job must not stay 'staging'
        logger.exception("Staging for paper crawl job %s crashed", job_id)
        _release(job_id)
    # Advisory metadata check, after the downloads so a slow model never holds them up.
    for staging_id in staged_ids:
        await asyncio.to_thread(check_in_background, staging_id)


async def _stage_one(connection: Connection, job: dict, candidate: dict, user_id: str) -> dict | None:
    try:
        staged = get_staged_by_doi(connection, candidate["doi"]) if candidate["doi"] else None
        if staged is None:
            content = await _download_pdf(candidate["oa_pdf_url"])
            staged = _write_staged_paper(
                connection,
                content=content,
                actor_user_id=user_id,
                row={
                    "doi": candidate["doi"],
                    "title": candidate["title"],
                    "year": candidate["year"],
                    "submission_id": None,
                    "reference_id": None,
                    "source_db": candidate["source_db"],
                    "source_url": candidate["oa_pdf_url"],
                    "license": candidate["license"],
                    "oa_status": candidate["oa_status"],
                    "source_kind": "ai_crawl",
                    "review_kind": "human_approval",
                    "original_filename": None,
                    "crawl_candidate_id": candidate["id"],
                },
                manifest_extra={
                    "crawl_job_id": job["id"],
                    "crawl_candidate_id": candidate["id"],
                    "topic": job["topic"],
                    "ai_relevance": candidate["ai_relevance"],
                    "ai_reason": candidate["ai_reason"],
                    "copy_kind": candidate["copy_kind"],
                },
                audit_action="paper_staged_from_ai_crawl",
            )
        connection.execute(
            "UPDATE paper_crawl_candidates SET decision = 'staged', staging_id = %s, error = NULL WHERE id = %s",
            (staged["id"], candidate["id"]),
        )
        return staged
    except StagingError as exc:
        connection.rollback()
        _fail_candidate(connection, candidate["id"], str(exc))
    except Exception:  # noqa: BLE001 - one bad paper must not stop the rest
        logger.exception("Could not stage crawl candidate %s", candidate["id"])
        connection.rollback()
        _fail_candidate(connection, candidate["id"], "VERILEARN could not stage this paper; see the server log.")
    return None


def _fail_candidate(connection: Connection, candidate_id: str, message: str) -> None:
    connection.execute(
        "UPDATE paper_crawl_candidates SET decision = 'failed', error = %s WHERE id = %s",
        (message[:500], candidate_id),
    )


def _release(job_id: str) -> None:
    try:
        with psycopg.connect(settings.database_url) as connection:
            connection.execute(
                "UPDATE paper_crawl_jobs SET status = 'ready' WHERE id = %s AND status = 'staging'", (job_id,)
            )
    except Exception:  # noqa: BLE001
        logger.exception("Could not release paper crawl job %s", job_id)


def recover_interrupted_staging() -> None:
    """A restart mid-download leaves approved papers approved; the job just needs releasing."""
    try:
        with psycopg.connect(settings.database_url) as connection:
            connection.execute("UPDATE paper_crawl_jobs SET status = 'ready' WHERE status = 'staging'")
    except Exception:  # noqa: BLE001
        logger.exception("Could not recover interrupted crawl staging")
