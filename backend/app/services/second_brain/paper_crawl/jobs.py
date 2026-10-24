"""Crawl-job lifecycle: queue, plan, search, screen, and report a shortlist.

Same shape as `vault_cli`: the route records a queued row and commits, a
background task runs it on its own connection, and a restart fails anything it
interrupted. Phase 1 stops at the shortlist; nothing is downloaded.
"""

import asyncio
import json
import logging
from uuid import uuid4

import psycopg
from psycopg import Connection
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from app.core.config import settings
from app.services.ai_settings import load_runtime_ai_config
from app.services.second_brain.paper_crawl.planner import plan_queries
from app.services.second_brain.paper_crawl.screener import PROMPT_VERSION, screen_candidates
from app.services.second_brain.paper_crawl.search import drop_excluded, search_topic

logger = logging.getLogger(__name__)

# Unranked papers sort after every ranked one, so an AI outage still leaves a
# usable (if unsorted) list.
_RELEVANCE_ORDER = "CASE ai_relevance WHEN 'high' THEN 0 WHEN 'medium' THEN 1 WHEN 'low' THEN 2 WHEN 'off_topic' THEN 4 ELSE 3 END"


class CrawlJobBusy(Exception):
    """The requester already has a job running."""


def create_job(
    connection: Connection,
    *,
    topic: str,
    keywords: list[str],
    year_from: int | None,
    year_to: int | None,
    user_id: str,
) -> dict:
    """Record a queued job. The caller commits, then schedules `execute_job`."""
    job_id = str(uuid4())
    params = {"keywords": keywords, "year_from": year_from, "year_to": year_to}
    try:
        connection.execute(
            """
            INSERT INTO paper_crawl_jobs (id, topic, params_json, created_by_user_id)
            VALUES (%s, %s, %s::jsonb, %s)
            """,
            (job_id, " ".join(topic.split()), json.dumps(params), user_id),
        )
    except UniqueViolation as exc:
        connection.rollback()
        raise CrawlJobBusy("You already have a paper search running. Wait for it to finish.") from exc
    connection.execute(
        """
        INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
        VALUES (%s, %s, 'paper_crawl_job', %s, 'paper_crawl_requested', %s::jsonb)
        """,
        (str(uuid4()), user_id, job_id, json.dumps({"topic": topic, **params})),
    )
    return get_job(connection, job_id)


async def execute_job(job_id: str) -> None:
    """Run a queued job to a shortlist. Never raises (background task)."""
    try:
        with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
            job = connection.execute("SELECT * FROM paper_crawl_jobs WHERE id = %s", (job_id,)).fetchone()
            if job is None or job["status"] != "queued":
                return
            config = load_runtime_ai_config(connection)
            _set_status(connection, job_id, "searching", started=True)
            params = job["params_json"] or {}

            # The CLI provider is a blocking subprocess; keep it off the event loop.
            plan, plan_status = await asyncio.to_thread(
                plan_queries, job["topic"], params.get("keywords") or [], config, connection
            )
            candidates = await search_topic(
                [item.query for item in plan.queries],
                year_from=params.get("year_from"),
                year_to=params.get("year_to"),
            )
            candidates, excluded_count = drop_excluded(candidates, plan.exclude_terms)
            connection.execute(
                "UPDATE paper_crawl_jobs SET query_plan_json = %s::jsonb WHERE id = %s",
                (json.dumps({"status": plan_status, **plan.model_dump(), "excluded_count": excluded_count}), job_id),
            )
            connection.commit()

            _set_status(connection, job_id, "screening")
            screens, screening_status = await asyncio.to_thread(
                screen_candidates, job["topic"], candidates, config, connection
            )
            for candidate, screen in zip(candidates, screens, strict=True):
                _insert_candidate(connection, job_id, candidate, screen)
            connection.execute(
                """
                UPDATE paper_crawl_jobs
                SET status = 'ready', screening_status = %s, ai_provider = %s, ai_model = %s,
                    candidate_count = %s, finished_at = NOW()
                WHERE id = %s
                """,
                (
                    screening_status,
                    config.provider if config.is_ready else None,
                    config.model if config.is_ready else None,
                    len(candidates),
                    job_id,
                ),
            )
            connection.commit()
    except Exception:  # noqa: BLE001 - detached task; the row must not stay running
        logger.exception("Paper crawl job %s crashed", job_id)
        _mark_failed(job_id, "The paper search could not finish; see the server log.")


def _set_status(connection: Connection, job_id: str, status: str, *, started: bool = False) -> None:
    connection.execute(
        f"UPDATE paper_crawl_jobs SET status = %s{', started_at = NOW()' if started else ''} WHERE id = %s",
        (status, job_id),
    )
    connection.commit()


def _insert_candidate(connection: Connection, job_id: str, candidate: dict, screen) -> None:
    connection.execute(
        """
        INSERT INTO paper_crawl_candidates (
          id, job_id, dedupe_key, doi, title, authors_json, year, venue, abstract, source_db,
          landing_page_url, oa_pdf_url, license, oa_status, copy_kind, copy_label,
          ai_relevance, ai_confidence, ai_reason, paper_type, prompt_version
        ) VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (job_id, dedupe_key) DO NOTHING
        """,
        (
            str(uuid4()),
            job_id,
            candidate["dedupe_key"],
            candidate["doi"],
            candidate["title"] or "(untitled)",
            json.dumps(candidate["authors"]),
            candidate["year"],
            candidate["venue"],
            candidate["abstract"],
            candidate["source_db"],
            candidate["landing_page_url"],
            candidate["oa_pdf_url"],
            candidate["license"],
            candidate["oa_status"],
            candidate["copy_kind"],
            candidate["copy_label"],
            screen.relevance if screen else None,
            screen.confidence if screen else None,
            screen.reason if screen else None,
            screen.paper_type if screen else None,
            PROMPT_VERSION if screen else None,
        ),
    )


def _mark_failed(job_id: str, message: str) -> None:
    try:
        with psycopg.connect(settings.database_url) as connection:
            connection.execute(
                """
                UPDATE paper_crawl_jobs SET status = 'failed', error = %s, finished_at = NOW()
                WHERE id = %s AND status IN ('queued', 'searching', 'screening')
                """,
                (message, job_id),
            )
    except Exception:  # noqa: BLE001
        logger.exception("Could not mark paper crawl job %s failed", job_id)


def get_job(connection: Connection, job_id: str) -> dict | None:
    job = connection.execute(
        """
        SELECT j.*, u.name AS created_by_name
        FROM paper_crawl_jobs j JOIN users u ON u.id = j.created_by_user_id
        WHERE j.id = %s
        """,
        (job_id,),
    ).fetchone()
    if job is None:
        return None
    candidates = connection.execute(
        f"""
        SELECT * FROM paper_crawl_candidates WHERE job_id = %s
        ORDER BY {_RELEVANCE_ORDER}, ai_confidence DESC NULLS LAST, (oa_pdf_url IS NULL), year DESC NULLS LAST
        """,
        (job_id,),
    ).fetchall()
    return {**job, "candidates": candidates}


def list_jobs(connection: Connection, limit: int = 20) -> list[dict]:
    return connection.execute(
        """
        SELECT j.*, u.name AS created_by_name
        FROM paper_crawl_jobs j JOIN users u ON u.id = j.created_by_user_id
        ORDER BY j.created_at DESC LIMIT %s
        """,
        (limit,),
    ).fetchall()


def recover_interrupted_crawl_jobs() -> None:
    """Fail jobs a backend restart left in flight (their task is gone)."""
    try:
        with psycopg.connect(settings.database_url) as connection:
            connection.execute(
                """
                UPDATE paper_crawl_jobs
                SET status = 'failed', error = 'Interrupted by a server restart. Start the search again.',
                    finished_at = NOW()
                WHERE status IN ('queued', 'searching', 'screening')
                """
            )
    except Exception:  # noqa: BLE001
        logger.exception("Could not recover interrupted paper crawl jobs")
