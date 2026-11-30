import json
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from psycopg import Connection

from app.schemas.analysis import (
    CitationDetail,
    ParsedDocumentDetail,
    ReferenceDetail,
    ReferenceVerificationDetail,
    SubmissionAnalysis,
)
from app.services.parsing.docx_parser import (
    PARSER_NAME,
    PARSER_VERSION,
    parse_docx,
    parse_markdown,
)


def _new_id() -> str:
    return str(uuid4())


def analyze_submission(
    connection: Connection,
    submission_id: str,
    *,
    actor_user_id: str | None = None,
) -> ParsedDocumentDetail:
    """Parse the submission's current version.

    `actor_user_id` is the authenticated principal that triggered the run and is
    recorded on the audit events. Analysis events used to be written with a null
    actor, so the trail could not answer who ran a check - during the flow review
    a verification run appeared that could not be attributed to any call made.
    It stays optional because scripts and tests drive the service directly.
    """
    version = connection.execute(
        """
        SELECT tv.id, tv.file_path, tv.original_filename, tv.file_mime_type,
               tv.markdown_path, tv.markdown_status, tv.markdown_warnings
        FROM submissions s
        JOIN thesis_versions tv ON tv.id = s.current_version_id
        WHERE s.id = %s
        """,
        (submission_id,),
    ).fetchone()
    if version is None:
        raise KeyError(submission_id)

    file_path = Path(version["file_path"])
    suffix = file_path.suffix.lower()
    mime_type = version["file_mime_type"] or ""
    source_format = suffix.lstrip(".") or "unknown"
    is_docx = suffix == ".docx" or "wordprocessingml.document" in mime_type

    # DOCX is read directly. Every other accepted format is read through the
    # Markdown review copy produced at upload, so PDF, TXT, and Markdown reach
    # the same citation and bibliography extraction instead of being accepted
    # and then skipped.
    if is_docx:
        try:
            parsed = parse_docx(file_path)
        except Exception as exc:
            return _record_failed_parse(
                connection,
                thesis_version_id=version["id"],
                actor_user_id=actor_user_id,
                source_format="docx",
                uncertainty_flags=["docx_parse_error", exc.__class__.__name__],
            )
    else:
        markdown_path = Path(version["markdown_path"]) if version["markdown_path"] else None
        if version["markdown_status"] != "converted" or markdown_path is None:
            # Conversion failed - a PDF with Docling absent is the common case.
            # Recorded as its own flag so "we could not read this file" is never
            # mistaken for "we read it and found nothing".
            return _record_failed_parse(
                connection,
                thesis_version_id=version["id"],
                actor_user_id=actor_user_id,
                source_format=source_format,
                uncertainty_flags=[
                    "markdown_conversion_unavailable",
                    f"markdown_status_{version['markdown_status'] or 'missing'}",
                ],
            )
        try:
            parsed = parse_markdown(markdown_path, source_format=source_format)
            text_layer_flags = [
                flag for flag in (version["markdown_warnings"] or [])
                if flag.startswith("pdf_text_layer_")
            ]
            if text_layer_flags:
                parsed = replace(
                    parsed,
                    status="needs_review",
                    uncertainty_flags=[*parsed.uncertainty_flags, *text_layer_flags],
                )
        except Exception as exc:
            return _record_failed_parse(
                connection,
                thesis_version_id=version["id"],
                actor_user_id=actor_user_id,
                source_format=source_format,
                uncertainty_flags=["markdown_parse_error", exc.__class__.__name__],
            )
    parsed_document_id = _new_id()

    with connection.transaction():
        connection.execute(
            """
            UPDATE submissions
            SET status = CASE
                  WHEN status IN ('approved', 'rejected', 'revision_required', 'review_required')
                  THEN status ELSE 'analyzing' END,
                updated_at = NOW()
            WHERE id = %s
            """,
            (submission_id,),
        )
        connection.execute(
            """
            INSERT INTO parsed_documents (
              id,
              thesis_version_id,
              parser_name,
              parser_version,
              source_format,
              status,
              extracted_text,
              paragraph_count,
              citation_count,
              reference_count,
              uncertainty_flags
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
            """,
            (
                parsed_document_id,
                version["id"],
                PARSER_NAME,
                PARSER_VERSION,
                parsed.source_format,
                parsed.status,
                parsed.extracted_text,
                parsed.paragraph_count,
                len(parsed.citations),
                len(parsed.references),
                json.dumps(parsed.uncertainty_flags),
            ),
        )

        for citation in parsed.citations:
            connection.execute(
                """
                INSERT INTO citations (
                  id,
                  parsed_document_id,
                  thesis_version_id,
                  raw_text,
                  normalized_text,
                  context_text,
                  paragraph_index,
                  character_start,
                  character_end,
                  extraction_confidence,
                  uncertainty_flags
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    _new_id(),
                    parsed_document_id,
                    version["id"],
                    citation.raw_text,
                    citation.normalized_text,
                    citation.context_text,
                    citation.paragraph_index,
                    citation.character_start,
                    citation.character_end,
                    citation.extraction_confidence,
                    json.dumps(citation.uncertainty_flags),
                ),
            )

        for reference in parsed.references:
            connection.execute(
                """
                INSERT INTO document_references (
                  id,
                  parsed_document_id,
                  thesis_version_id,
                  raw_text,
                  title,
                  authors_text,
                  publication_year,
                  doi,
                  bibliography_index,
                  extraction_confidence,
                  uncertainty_flags
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    _new_id(),
                    parsed_document_id,
                    version["id"],
                    reference.raw_text,
                    reference.title,
                    reference.authors_text,
                    reference.publication_year,
                    reference.doi,
                    reference.bibliography_index,
                    reference.extraction_confidence,
                    json.dumps(reference.uncertainty_flags),
                ),
            )

        connection.execute(
            """
            UPDATE submissions
            SET status = CASE
                  WHEN status IN ('approved', 'rejected', 'revision_required', 'review_required')
                  THEN status ELSE 'uploaded' END,
                updated_at = NOW()
            WHERE id = %s
            """,
            (submission_id,),
        )
        _insert_audit_event(
            connection,
            actor_user_id=actor_user_id,
            entity_id=parsed_document_id,
            action="parsed",
            details={
                "submission_id": submission_id,
                "thesis_version_id": version["id"],
                "citation_count": len(parsed.citations),
                "reference_count": len(parsed.references),
                "uncertainty_flags": parsed.uncertainty_flags,
            },
        )

    return _get_parsed_document(connection, parsed_document_id)


def get_submission_analysis(connection: Connection, submission_id: str) -> SubmissionAnalysis:
    row = connection.execute(
        """
        SELECT id, current_version_id
        FROM submissions
        WHERE id = %s
        """,
        (submission_id,),
    ).fetchone()
    if row is None:
        raise KeyError(submission_id)

    parsed_rows = connection.execute(
        """
        SELECT pd.id
        FROM parsed_documents pd
        JOIN thesis_versions tv ON tv.id = pd.thesis_version_id
        WHERE tv.submission_id = %s
        ORDER BY pd.created_at DESC
        """,
        (submission_id,),
    ).fetchall()

    return SubmissionAnalysis(
        submission_id=row["id"],
        current_version_id=row["current_version_id"],
        analyses=[_get_parsed_document(connection, parsed_row["id"]) for parsed_row in parsed_rows],
    )


def reload_parsed_document(connection: Connection, parsed_document_id: str) -> ParsedDocumentDetail:
    """Re-read a parsed document with everything now attached to it.

    analyze_submission returns the document as it stood at parse time, before any
    verification rows exist. Callers that run verification afterwards and then
    report the result need the current state, or every reference in their
    response carries a null latest_verification while the stored rows say
    otherwise.
    """
    return _get_parsed_document(connection, parsed_document_id)


def _record_failed_parse(
    connection: Connection,
    *,
    thesis_version_id: str,
    source_format: str,
    uncertainty_flags: list[str],
    actor_user_id: str | None = None,
) -> ParsedDocumentDetail:
    parsed_document_id = _new_id()
    with connection.transaction():
        connection.execute(
            """
            INSERT INTO parsed_documents (
              id,
              thesis_version_id,
              parser_name,
              parser_version,
              source_format,
              status,
              uncertainty_flags
            )
            VALUES (%s, %s, %s, %s, %s, 'failed', %s::jsonb)
            """,
            (
                parsed_document_id,
                thesis_version_id,
                PARSER_NAME,
                PARSER_VERSION,
                source_format,
                json.dumps(uncertainty_flags),
            ),
        )
        _insert_audit_event(
            connection,
            actor_user_id=actor_user_id,
            entity_id=parsed_document_id,
            action="parse_failed",
            details={
                "thesis_version_id": thesis_version_id,
                "uncertainty_flags": uncertainty_flags,
            },
        )

    return _get_parsed_document(connection, parsed_document_id)


def _get_parsed_document(connection: Connection, parsed_document_id: str) -> ParsedDocumentDetail:
    row = connection.execute(
        """
        SELECT
          id,
          thesis_version_id,
          parser_name,
          parser_version,
          source_format,
          status,
          paragraph_count,
          citation_count,
          reference_count,
          uncertainty_flags,
          created_at
        FROM parsed_documents
        WHERE id = %s
        """,
        (parsed_document_id,),
    ).fetchone()

    citation_rows = connection.execute(
        """
        SELECT
          id,
          raw_text,
          normalized_text,
          context_text,
          paragraph_index,
          character_start,
          character_end,
          extraction_confidence,
          uncertainty_flags
        FROM citations
        WHERE parsed_document_id = %s
        ORDER BY paragraph_index ASC, character_start ASC
        """,
        (parsed_document_id,),
    ).fetchall()
    reference_rows = connection.execute(
        """
        SELECT
          id,
          raw_text,
          title,
          authors_text,
          publication_year,
          doi,
          bibliography_index,
          extraction_confidence,
          uncertainty_flags
        FROM document_references
        WHERE parsed_document_id = %s
        ORDER BY bibliography_index ASC
        """,
        (parsed_document_id,),
    ).fetchall()
    verification_rows = connection.execute(
        """
        SELECT DISTINCT ON (reference_id)
          id,
          reference_id,
          source,
          status,
          matched_doi,
          matched_title,
          matched_authors_text,
          matched_publication_year,
          matched_venue,
          confidence,
          match_explanation,
          uncertainty_flags,
          evidence_json,
          created_at
        FROM reference_verifications
        WHERE parsed_document_id = %s AND source = 'crossref'
        ORDER BY reference_id, created_at DESC
        """,
        (parsed_document_id,),
    ).fetchall()
    # Kept as a separate query rather than one DISTINCT ON over every source: the
    # AI plausibility row is newer than the Crossref row it comments on, so a
    # single "latest per reference" would hide the Crossref evidence behind it.
    plausibility_rows = connection.execute(
        """
        SELECT DISTINCT ON (reference_id)
          id,
          reference_id,
          source,
          status,
          matched_doi,
          matched_title,
          matched_authors_text,
          matched_publication_year,
          matched_venue,
          confidence,
          match_explanation,
          uncertainty_flags,
          evidence_json,
          created_at
        FROM reference_verifications
        WHERE parsed_document_id = %s AND source = 'ai_plausibility'
        ORDER BY reference_id, created_at DESC
        """,
        (parsed_document_id,),
    ).fetchall()
    verifications_by_reference_id = {
        row["reference_id"]: ReferenceVerificationDetail(**row) for row in verification_rows
    }
    plausibility_by_reference_id = {
        row["reference_id"]: ReferenceVerificationDetail(**row) for row in plausibility_rows
    }

    return ParsedDocumentDetail(
        id=row["id"],
        thesis_version_id=row["thesis_version_id"],
        parser_name=row["parser_name"],
        parser_version=row["parser_version"],
        source_format=row["source_format"],
        status=row["status"],
        paragraph_count=row["paragraph_count"],
        citation_count=row["citation_count"],
        reference_count=row["reference_count"],
        uncertainty_flags=row["uncertainty_flags"],
        created_at=row["created_at"],
        citations=[CitationDetail(**citation) for citation in citation_rows],
        references=[
            ReferenceDetail(
                **reference,
                latest_verification=verifications_by_reference_id.get(reference["id"]),
                plausibility_assessment=plausibility_by_reference_id.get(reference["id"]),
            )
            for reference in reference_rows
        ],
    )


def _insert_audit_event(
    connection: Connection,
    *,
    entity_id: str,
    action: str,
    details: dict,
    actor_user_id: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_events (
          id, actor_user_id, entity_type, entity_id, action, details_json
        )
        VALUES (%s, %s, 'parsed_document', %s, %s, %s::jsonb)
        """,
        (_new_id(), actor_user_id, entity_id, action, json.dumps(details)),
    )
