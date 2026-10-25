"""AI metadata check of a staged paper: is this PDF the paper it claims to be?

A supervisor approved the crawl candidate or chose the upload, so this is a
second opinion, not a gate: it reads the first pages and says whether the
title, DOI and year the paper was staged under appear there. It catches the
cases a person skims past - a publisher cover page, a different paper behind
the same link, an author manuscript of a related work.

Advisory only. The result is stored on the staging row and shown in the
ledger; nothing is imported or rejected because of it. A check that cannot run
(no text layer, no PDF library, no ready AI provider) is `unavailable`, never
a pass.

Only the PDF's first pages and the claimed metadata go to the AI provider -
never student text.
"""

import json
import logging
from typing import Literal
from uuid import uuid4

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, ValidationError

from app.core.config import settings
from app.services.ai_settings import AIProviderError, load_runtime_ai_config, run_provider_prompt

logger = logging.getLogger("verilearn.second_brain_ai_check")

PROMPT_VERSION = "second-brain-metadata-check-v1"
FIRST_PAGES = 3
MAX_TEXT_CHARS = 8000
MIN_TEXT_CHARS = 200

SYSTEM_PROMPT = """You check whether a PDF is the academic paper it is claimed to be.
You receive the claimed title, DOI and year, and the text of the PDF's first pages.
Judge only from that text. Do not use outside knowledge of the paper.

- consistent: the claimed title clearly appears as this document's title, and any
  claimed DOI or year that appears does not contradict it.
- mismatch: the first pages are clearly a different work (different title or DOI),
  or only a cover/notice page with no sign of the claimed paper.
- uncertain: the text is too short, garbled, or ambiguous to tell.

Say what you found, in short factual reasons. Never guess a DOI or year that is not in the text."""


class MetadataCheck(BaseModel):
    verdict: Literal["consistent", "uncertain", "mismatch"]
    title_found: bool
    doi_found: bool | None = Field(None, description="null when no DOI was claimed")
    year_found: bool | None = Field(None, description="null when no year was claimed")
    identified_title: str | None = Field(None, description="The document's own title as it appears, if any")
    reasons: list[str] = Field(default_factory=list, max_length=5)
    confidence: float = Field(ge=0, le=1)


def extract_first_pages(pdf_path: str, pages: int = FIRST_PAGES) -> str | None:
    """Text of the first pages, or None when it cannot be read.

    pypdfium2 ships with Docling (the `document-conversion` extra). It reads the
    text layer directly, which takes milliseconds where a Docling conversion
    takes minutes; a scanned PDF without a text layer yields None.
    """
    try:
        import pypdfium2
    except ImportError:
        return None
    try:
        document = pypdfium2.PdfDocument(pdf_path)
        try:
            text = "\n".join(
                document[index].get_textpage().get_text_range() for index in range(min(pages, len(document)))
            )
        finally:
            document.close()
    except Exception:  # noqa: BLE001 - a broken PDF is "cannot read", not a crash
        logger.warning("Could not read text from %s", pdf_path, exc_info=True)
        return None
    text = " ".join(text.split())
    return text[:MAX_TEXT_CHARS] if len(text) >= MIN_TEXT_CHARS else None


def check_staged_paper(connection: Connection, staging_id: str) -> dict:
    """Run (or re-run) the check for one staged paper and store the outcome."""
    row = connection.execute(
        "SELECT id, title, doi, year, pdf_path FROM second_brain_staging WHERE id = %s",
        (staging_id,),
    ).fetchone()
    if row is None:
        raise KeyError(staging_id)

    status, result = _assess(connection, row)
    connection.execute(
        """
        UPDATE second_brain_staging
        SET ai_check_status = %s, ai_check_json = %s::jsonb, ai_checked_at = NOW(), updated_at = NOW()
        WHERE id = %s
        """,
        (status, json.dumps(result), staging_id),
    )
    connection.execute(
        """
        INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
        VALUES (%s, NULL, 'second_brain_staging', %s, 'ai_metadata_check', %s::jsonb)
        """,
        (str(uuid4()), staging_id, json.dumps({"status": status, **result})),
    )
    return {"status": status, **result}


def _assess(connection: Connection, row: dict) -> tuple[str, dict]:
    config = load_runtime_ai_config(connection)
    if not config.is_ready:
        return "unavailable", {"reason": "AI verification is turned off or not configured."}
    text = extract_first_pages(row["pdf_path"])
    if text is None:
        return "unavailable", {
            "reason": "No readable text in the first pages (scanned PDF, or the PDF library is not installed)."
        }
    payload = {
        "prompt_version": PROMPT_VERSION,
        "claimed": {"title": row["title"], "doi": row["doi"], "year": row["year"]},
        "first_pages_text": text,
    }
    try:
        output = run_provider_prompt(
            f"{SYSTEM_PROMPT}\n\nReply with a single JSON object matching this schema and nothing else — "
            f"no Markdown fence, no preamble:\n{json.dumps(MetadataCheck.model_json_schema())}",
            payload,
            provider=config.provider,
            model=config.model,
            connection=connection,
            kind="second_brain_metadata_check",
            prompt_version=PROMPT_VERSION,
            validate=MetadataCheck.model_validate_json,
        )
        check = MetadataCheck.model_validate_json(output)
    except (AIProviderError, ValidationError, ValueError) as exc:
        logger.warning("AI metadata check failed for staging %s: %s", row["id"], exc)
        return "unavailable", {"reason": f"The AI check could not complete ({type(exc).__name__})."}
    return check.verdict, {**check.model_dump(), "provider": config.provider, "model": config.model}


def check_in_background(staging_id: str) -> None:
    """Background-task entry point after staging. Never raises."""
    try:
        with psycopg.connect(settings.database_url, row_factory=dict_row) as connection:
            check_staged_paper(connection, staging_id)
            connection.commit()
    except Exception:  # noqa: BLE001 - detached task; the row stays 'pending' and can be re-run
        logger.exception("AI metadata check crashed for staging %s", staging_id)
