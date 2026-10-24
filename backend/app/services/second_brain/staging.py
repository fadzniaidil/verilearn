"""Stage a supervisor-approved paper for import into the Second Brain vault.

The vault is owned by its own tooling: `vault_manager.py` converts, ingests and
validates. VERILEARN only hands it a PDF and a manifest in
`SECOND_BRAIN_STAGING_DIR`; it never writes into the vault itself. That keeps
one path into the evidence base, and that path runs the vault's validation.

Only a crawl candidate with a resolved open-access PDF can be staged, and only
on a supervisor's explicit request. Nothing is downloaded automatically.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from psycopg import Connection

from app.core.config import settings
from app.services.references.crossref import normalize_doi

# A thesis-length PDF is a few MB; anything far larger is not a paper.
MAX_PDF_BYTES = 60 * 1024 * 1024


class StagingError(Exception):
    """A paper could not be staged; the message is safe to show the supervisor."""


async def stage_reference_paper(
    connection: Connection, *, submission_id: str, reference_id: str, actor_user_id: str
) -> dict:
    """Download the candidate's open-access PDF and write it with a manifest.

    Idempotent per DOI: a paper already staged from any submission is returned
    as-is rather than downloaded again.
    """
    candidate = connection.execute(
        """
        SELECT rcr.candidate_title, rcr.candidate_doi, rcr.source_db, rcr.status, rcr.candidate_year,
               rcr.evidence_json->>'candidate_full_text_url' AS pdf_url,
               rcr.evidence_json->>'candidate_license' AS license,
               rcr.evidence_json->>'candidate_oa_status' AS oa_status,
               dr.raw_text
        FROM reference_crawl_recommendations rcr
        JOIN document_references dr ON dr.id = rcr.reference_id
        WHERE rcr.reference_id = %s AND rcr.submission_id = %s
        """,
        (reference_id, submission_id),
    ).fetchone()
    if candidate is None:
        raise KeyError(reference_id)
    if candidate["status"] != "candidate_found" or not candidate["candidate_doi"]:
        raise StagingError("Only a matched candidate with a DOI can be added to the Second Brain.")
    if not candidate["pdf_url"]:
        raise StagingError(
            "No open-access copy of this paper was found. Obtain it through the library instead."
        )

    doi = normalize_doi(candidate["candidate_doi"])
    existing = get_staged_by_doi(connection, doi)
    if existing is not None:
        return existing

    content = await _download_pdf(candidate["pdf_url"])
    return _write_staged_paper(
        connection,
        content=content,
        actor_user_id=actor_user_id,
        row={
            "doi": doi,
            "title": candidate["candidate_title"],
            "year": candidate["candidate_year"],
            "submission_id": submission_id,
            "reference_id": reference_id,
            "source_db": candidate["source_db"],
            "source_url": candidate["pdf_url"],
            "license": candidate["license"],
            "oa_status": candidate["oa_status"],
            "source_kind": "crawl",
            "review_kind": "human_approval",
            "original_filename": None,
        },
        manifest_extra={"cited_as": candidate["raw_text"]},
        audit_action="paper_staged_for_second_brain",
    )


async def stage_uploaded_pdf(
    connection: Connection,
    *,
    content: bytes,
    filename: str | None,
    title: str,
    doi: str | None,
    year: int | None,
    actor_user_id: str,
) -> dict:
    """Stage a PDF a supervisor or admin uploaded by hand.

    The uploader chose the paper, so they are its human reviewer
    (`review_kind = human_upload`). Duplicates are caught by DOI and by file
    hash; either returns the existing row instead of a second copy.
    """
    title = " ".join((title or "").split())
    if not title:
        raise StagingError("A title is required.")
    if len(content) > MAX_PDF_BYTES:
        raise StagingError("The file is too large to be a paper.")
    if not content.startswith(b"%PDF"):
        raise StagingError("The file is not a PDF.")
    if year is not None and not 1800 <= year <= datetime.now(UTC).year + 1:
        raise StagingError("The year is not plausible.")
    cleaned_doi = normalize_doi(doi) if doi and doi.strip() else None
    if cleaned_doi:
        existing = get_staged_by_doi(connection, cleaned_doi)
        if existing is not None:
            return existing
    existing = _get_staged_by_sha256(connection, hashlib.sha256(content).hexdigest())
    if existing is not None:
        return existing
    return _write_staged_paper(
        connection,
        content=content,
        actor_user_id=actor_user_id,
        row={
            "doi": cleaned_doi,
            "title": title,
            "year": year,
            "submission_id": None,
            "reference_id": None,
            "source_db": None,
            "source_url": None,
            "license": None,
            "oa_status": None,
            "source_kind": "manual_upload",
            "review_kind": "human_upload",
            "original_filename": (filename or "")[:255] or None,
        },
        manifest_extra={},
        audit_action="paper_uploaded_for_second_brain",
    )


def _write_staged_paper(
    connection: Connection,
    *,
    content: bytes,
    actor_user_id: str,
    row: dict,
    manifest_extra: dict,
    audit_action: str,
) -> dict:
    """Write PDF + manifest, then the ledger row and audit event, as one unit.

    The row is the audit record; files without one would be an unapproved
    hand-off to the vault, so the files are removed if the row cannot be written.
    """
    sha256 = hashlib.sha256(content).hexdigest()
    existing = _get_staged_by_sha256(connection, sha256)
    if existing is not None:
        return existing
    staging_id = str(uuid4())
    directory = Path(settings.second_brain_staging_dir)
    directory.mkdir(parents=True, exist_ok=True)
    pdf_path = directory / f"{staging_id}.pdf"
    manifest_path = directory / f"{staging_id}.json"
    manifest = {
        "staging_id": staging_id,
        "doi": row["doi"],
        "title": row["title"],
        "year": row["year"],
        **manifest_extra,
        "source_kind": row["source_kind"],
        "source_db": row["source_db"],
        "source_url": row["source_url"],
        "license": row["license"],
        "oa_status": row["oa_status"],
        "original_filename": row["original_filename"],
        "pdf_file": pdf_path.name,
        "sha256": sha256,
        "approved_by_user_id": actor_user_id,
        "approved_at": datetime.now(UTC).isoformat(),
        "submission_id": row["submission_id"],
        "reference_id": row["reference_id"],
    }
    pdf_path.write_bytes(content)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    try:
        connection.execute(
            """
            INSERT INTO second_brain_staging (
              id, doi, title, year, submission_id, reference_id, source_db, source_url,
              license, oa_status, source_kind, review_kind, original_filename,
              pdf_path, manifest_path, file_size_bytes, sha256, approved_by_user_id, crawl_candidate_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                staging_id, row["doi"], row["title"], row["year"], row["submission_id"],
                row["reference_id"], row["source_db"], row["source_url"], row["license"],
                row["oa_status"], row["source_kind"], row["review_kind"], row["original_filename"],
                str(pdf_path), str(manifest_path), len(content), sha256, actor_user_id,
                row.get("crawl_candidate_id"),
            ),
        )
        connection.execute(
            """
            INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
            VALUES (%s, %s, 'second_brain_staging', %s, %s, %s::jsonb)
            """,
            (
                str(uuid4()), actor_user_id, staging_id, audit_action,
                json.dumps({key: row[key] for key in (
                    "doi", "title", "source_kind", "submission_id", "reference_id", "source_url", "license",
                )}),
            ),
        )
    except Exception:
        pdf_path.unlink(missing_ok=True)
        manifest_path.unlink(missing_ok=True)
        raise
    return _get_staged_by_sha256(connection, sha256)


def sync_import_results(connection: Connection) -> int:
    """Copy the vault's `<id>.result.json` hand-back files onto staging rows.

    The vault import step owns the outcome; this only reads it. Called before
    staging status is shown, so the review screen reflects the latest import
    without the vault tooling needing database access. Returns rows changed.
    """
    rows = connection.execute(
        """
        SELECT id, manifest_path, status, import_result_json
        FROM second_brain_staging WHERE status = 'staged'
        """
    ).fetchall()
    changed = 0
    for row in rows:
        result_path = Path(row["manifest_path"]).with_name(f"{row['id']}.result.json")
        try:
            result = json.loads(result_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if result == row["import_result_json"]:
            continue
        status = result.get("status") if result.get("status") in ("imported", "rejected") else "staged"
        connection.execute(
            """
            UPDATE second_brain_staging
            SET status = %s, import_result_json = %s::jsonb, import_checked_at = NOW(), updated_at = NOW()
            WHERE id = %s
            """,
            (status, json.dumps(result), row["id"]),
        )
        if status != "staged":
            connection.execute(
                """
                INSERT INTO audit_events (id, actor_user_id, entity_type, entity_id, action, details_json)
                VALUES (%s, NULL, 'second_brain_staging', %s, %s, %s::jsonb)
                """,
                (str(uuid4()), row["id"], f"paper_{status}_by_vault", json.dumps(result)),
            )
        changed += 1
    return changed


def _get_staged_by_sha256(connection: Connection, sha256: str) -> dict | None:
    return connection.execute(
        """
        SELECT id, doi, title, status, license, created_at, import_result_json, ai_check_status
        FROM second_brain_staging WHERE sha256 = %s
        """,
        (sha256,),
    ).fetchone()


def get_staged_by_doi(connection: Connection, doi: str) -> dict | None:
    return connection.execute(
        """
        SELECT id, doi, title, status, license, created_at, import_result_json, ai_check_status
        FROM second_brain_staging WHERE lower(doi) = lower(%s)
        """,
        (doi,),
    ).fetchone()


async def _download_pdf(url: str) -> bytes:
    if not url.startswith(("https://", "http://")):
        raise StagingError("The full-text link is not a web address.")
    headers = {"User-Agent": settings.crawler_user_agent, "Accept": "application/pdf"}
    chunks: list[bytes] = []
    try:
        async with httpx.AsyncClient(
            timeout=settings.crawler_request_timeout_seconds, follow_redirects=True
        ) as client:
            async with client.stream("GET", url, headers=headers) as response:
                if response.status_code != 200:
                    raise StagingError(f"The source answered HTTP {response.status_code}.")
                size = 0
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > MAX_PDF_BYTES:
                        raise StagingError("The file is too large to be a paper.")
                    chunks.append(chunk)
    except httpx.HTTPError as exc:
        raise StagingError(f"The PDF could not be downloaded ({type(exc).__name__}).") from exc
    content = b"".join(chunks)
    # Landing pages and login walls answer 200 with HTML; only a real PDF goes on.
    if not content.startswith(b"%PDF"):
        raise StagingError("The link returned a web page, not a PDF. Open it and download manually.")
    return content
