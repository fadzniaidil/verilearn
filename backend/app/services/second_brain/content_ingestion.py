import hashlib
import json
import shutil
from pathlib import Path
from uuid import uuid4

from psycopg import Connection

from app.core.config import settings
from app.schemas.research_library import ResearchLibraryContentVersion
from app.services.parsing.markdown_converter import convert_to_markdown, write_markdown


def ingest_research_paper_content(
    connection: Connection,
    paper_id: str,
    admin_user_id: str,
) -> ResearchLibraryContentVersion:
    source = connection.execute(
        """
        SELECT rcp.file_path
        FROM research_library_sources rls
        JOIN reference_crawler_papers rcp ON rcp.id = rls.crawler_paper_id
        WHERE rls.research_library_paper_id = %s AND rcp.file_path IS NOT NULL
        ORDER BY rcp.downloaded_at DESC NULLS LAST, rls.linked_at DESC
        LIMIT 1
        """,
        (paper_id,),
    ).fetchone()
    if source is None:
        raise ValueError("No locally downloaded paper file is available for content ingestion")

    source_path = _validated_source_path(source["file_path"])
    source_size = source_path.stat().st_size
    source_hash = _sha256(source_path)
    artifact_id = str(uuid4())

    with connection.transaction():
        exists = connection.execute(
            "SELECT 1 FROM research_library_papers WHERE id = %s FOR UPDATE",
            (paper_id,),
        ).fetchone()
        if exists is None:
            raise KeyError(paper_id)
        connection.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (paper_id,))
        row = connection.execute(
            """
            SELECT COALESCE(MAX(version_number), 0) + 1 AS version_number
            FROM research_library_content_versions
            WHERE research_library_paper_id = %s
            """,
            (paper_id,),
        ).fetchone()
        version_number = row["version_number"]
        artifact_dir = settings.second_brain_storage_dir / "papers" / paper_id / f"v{version_number}"
        artifact_dir.mkdir(parents=True, exist_ok=False)
        source_copy = artifact_dir / "source.pdf"
        markdown_path = artifact_dir / "extracted.md"
        temporary_copy = artifact_dir / ".source.pdf.tmp"
        shutil.copyfile(source_path, temporary_copy)
        temporary_copy.replace(source_copy)

        status = "completed"
        parser_engine = None
        warnings: list[str] = []
        error = None
        try:
            result = convert_to_markdown(
                source_copy,
                original_filename=source_path.name,
                mime_type="application/pdf",
            )
            write_markdown(markdown_path, result)
            parser_engine = result.parser_engine
            warnings = result.warnings
        except Exception as exc:
            status = "failed"
            error = f"{type(exc).__name__}: {exc}"[:1000]

        connection.execute(
            """
            INSERT INTO research_library_content_versions (
              id, research_library_paper_id, version_number, source_sha256,
              source_size_bytes, source_copy_path, markdown_path, extraction_status,
              parser_engine, parser_warnings, extraction_error, created_by_user_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
            """,
            (
                artifact_id, paper_id, version_number, source_hash, source_size,
                str(source_copy), str(markdown_path) if status == "completed" else None,
                status, parser_engine, json.dumps(warnings), error, admin_user_id,
            ),
        )
        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            ) VALUES (%s, %s, 'research_library_content_version', %s, 'paper_content_ingested', %s::jsonb)
            """,
            (
                str(uuid4()), admin_user_id, artifact_id,
                json.dumps({
                    "research_library_paper_id": paper_id,
                    "version_number": version_number,
                    "source_sha256": source_hash,
                    "source_size_bytes": source_size,
                    "extraction_status": status,
                    "parser_engine": parser_engine,
                }),
            ),
        )
    return get_content_version(connection, artifact_id)


def get_content_version(connection: Connection, artifact_id: str) -> ResearchLibraryContentVersion:
    row = connection.execute(
        """
        SELECT id, research_library_paper_id, version_number, source_sha256,
               source_size_bytes, extraction_status, parser_engine, parser_warnings,
               extraction_error, created_by_user_id, created_at
        FROM research_library_content_versions WHERE id = %s
        """,
        (artifact_id,),
    ).fetchone()
    if row is None:
        raise KeyError(artifact_id)
    return ResearchLibraryContentVersion(**row)


def get_content_markdown(connection: Connection, paper_id: str, artifact_id: str) -> str:
    row = connection.execute(
        """
        SELECT markdown_path FROM research_library_content_versions
        WHERE id = %s AND research_library_paper_id = %s AND extraction_status = 'completed'
        """,
        (artifact_id, paper_id),
    ).fetchone()
    if row is None or not row["markdown_path"]:
        raise KeyError(artifact_id)
    path = Path(row["markdown_path"])
    root = settings.second_brain_storage_dir.resolve()
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root):
        raise ValueError("Stored Markdown path is outside second-brain storage")
    return resolved.read_text(encoding="utf-8")


def _validated_source_path(value: str) -> Path:
    root = settings.crawler_download_dir.resolve()
    candidate = Path(value)
    if candidate.is_symlink():
        raise ValueError("Symbolic-link crawler files cannot be ingested")
    resolved = candidate.resolve(strict=True)
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError("Crawler paper path is outside configured download storage")
    if resolved.suffix.lower() != ".pdf":
        raise ValueError("Only downloaded PDF papers can be ingested")
    size = resolved.stat().st_size
    if size <= 0 or size > settings.max_upload_size_bytes:
        raise ValueError("Downloaded paper is empty or exceeds the configured size limit")
    with resolved.open("rb") as handle:
        if handle.read(5) != b"%PDF-":
            raise ValueError("Downloaded paper does not have a valid PDF header")
    return resolved


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
