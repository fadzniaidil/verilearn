from datetime import datetime, timezone

from psycopg import Connection

from app.schemas.evidence_workspace import (
    EvidenceWorkspace,
    EvidenceWorkspaceClaim,
    EvidenceWorkspaceReference,
)


def get_evidence_workspace(
    connection: Connection,
    supervisor_id: str,
    submission_id: str,
) -> EvidenceWorkspace:
    """Build a version-scoped, read-only evidence graph for an assigned supervisor."""
    context = connection.execute(
        """
        SELECT
          s.id AS submission_id,
          s.title,
          s.student_id,
          student.name AS student_name,
          s.supervisor_id,
          pd.id AS parsed_document_id,
          pd.thesis_version_id,
          pd.uncertainty_flags AS parser_uncertainty_flags
        FROM submissions s
        JOIN users student ON student.id = s.student_id
        JOIN parsed_documents pd ON pd.thesis_version_id = s.current_version_id
        WHERE s.id = %s
          AND s.supervisor_id = %s
          AND pd.status <> 'failed'
        ORDER BY pd.created_at DESC
        LIMIT 1
        """,
        (submission_id, supervisor_id),
    ).fetchone()
    if context is None:
        raise KeyError(submission_id)

    run = connection.execute(
        """
        SELECT id
        FROM claim_analysis_runs
        WHERE parsed_document_id = %s
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (context["parsed_document_id"],),
    ).fetchone()
    run_id = run["id"] if run else None

    claim_rows = []
    if run_id:
        claim_rows = connection.execute(
            """
            SELECT
              c.id,
              c.claim_text,
              c.paragraph_index,
              c.claim_type,
              c.extraction_confidence,
              c.logical_consistency_status,
              c.argument_strength,
              c.uncertainty_flags AS claim_uncertainty_flags,
              cer.support_status,
              cer.factuality_status,
              cer.alignment_score,
              cer.explanation,
              cer.citation_id,
              ci.raw_text AS citation_text,
              cer.reference_id,
              cer.uncertainty_flags AS evidence_uncertainty_flags
            FROM claims c
            JOIN claim_evidence_results cer ON cer.claim_id = c.id
            LEFT JOIN citations ci ON ci.id = cer.citation_id
            WHERE c.claim_analysis_run_id = %s
            ORDER BY c.paragraph_index, c.sentence_index, cer.created_at
            """,
            (run_id,),
        ).fetchall()

    claims = [_claim_from_row(row) for row in claim_rows]
    reference_rows = connection.execute(
        """
        SELECT
          dr.id,
          dr.title,
          dr.authors_text,
          dr.publication_year,
          dr.doi,
          dr.raw_text,
          rv.status AS verification_status,
          rv.confidence AS verification_confidence,
          rv.matched_venue,
          COALESCE(rv.uncertainty_flags, '[]'::jsonb) AS uncertainty_flags,
          ai.status AS plausibility_status,
          COUNT(DISTINCT c.id)::int AS linked_claim_count
        FROM document_references dr
        LEFT JOIN LATERAL (
          -- The primary record is always Crossref. Taking "the latest row"
          -- regardless of source let the AI assessment stand in for it, and
          -- because both are written in one transaction with the same
          -- created_at, which one a supervisor saw was arbitrary.
          SELECT status, confidence, matched_venue, uncertainty_flags
          FROM reference_verifications
          WHERE reference_id = dr.id AND source = 'crossref'
          ORDER BY created_at DESC, id DESC
          LIMIT 1
        ) rv ON TRUE
        LEFT JOIN LATERAL (
          -- The fabrication check is reported alongside, not instead: a source
          -- Crossref cannot confirm is not thereby fabricated, and the
          -- supervisor needs both answers to tell those apart.
          SELECT status
          FROM reference_verifications
          WHERE reference_id = dr.id AND source = 'ai_plausibility'
          ORDER BY created_at DESC, id DESC
          LIMIT 1
        ) ai ON TRUE
        LEFT JOIN claim_evidence_results cer ON cer.reference_id = dr.id
        LEFT JOIN claims c ON c.id = cer.claim_id AND c.claim_analysis_run_id = %s
        WHERE dr.parsed_document_id = %s
        GROUP BY dr.id, rv.status, rv.confidence, rv.matched_venue, rv.uncertainty_flags,
                 ai.status
        ORDER BY dr.bibliography_index
        """,
        (run_id, context["parsed_document_id"]),
    ).fetchall()
    references = [EvidenceWorkspaceReference(**row) for row in reference_rows]

    return EvidenceWorkspace(
        **context,
        claim_analysis_run_id=run_id,
        generated_at=datetime.now(timezone.utc),
        claim_count=len(claims),
        reference_count=len(references),
        review_required_count=sum(claim.requires_human_review for claim in claims),
        claims=claims,
        references=references,
    )


def _claim_from_row(row: dict) -> EvidenceWorkspaceClaim:
    uncertainty_flags = list(
        dict.fromkeys(
            [*(row["claim_uncertainty_flags"] or []), *(row["evidence_uncertainty_flags"] or [])]
        )
    )
    requires_review = (
        row["support_status"] != "supported"
        or row["factuality_status"] in {"uncertain", "conflicting", "not_checked"}
        or row["logical_consistency_status"] == "possible_conflict"
        or bool(uncertainty_flags)
    )
    return EvidenceWorkspaceClaim(
        id=row["id"],
        claim_text=row["claim_text"],
        paragraph_index=row["paragraph_index"],
        claim_type=row["claim_type"],
        extraction_confidence=row["extraction_confidence"],
        logical_consistency_status=row["logical_consistency_status"],
        argument_strength=row["argument_strength"],
        support_status=row["support_status"],
        factuality_status=row["factuality_status"],
        alignment_score=row["alignment_score"],
        explanation=row["explanation"],
        citation_id=row["citation_id"],
        citation_text=row["citation_text"],
        reference_id=row["reference_id"],
        uncertainty_flags=uncertainty_flags,
        requires_human_review=requires_review,
    )
