import json
from dataclasses import dataclass
from uuid import uuid4

from psycopg import Connection

from app.schemas.analysis import ReferenceVerificationBatch, ReferenceVerificationDetail
from app.services.references.crossref import (
    CrossrefClient,
    CrossrefLookup,
    CrossrefWork,
    author_overlap,
    normalize_doi,
    title_similarity,
)


@dataclass(frozen=True)
class ReferenceVerificationResult:
    source: str
    lookup: CrossrefLookup
    status: str
    confidence: float
    explanation: str
    uncertainty_flags: list[str]
    evidence_json: dict


def _new_id() -> str:
    return str(uuid4())


def verify_references_for_submission(connection: Connection, submission_id: str) -> ReferenceVerificationBatch:
    parsed_document = connection.execute(
        """
        SELECT pd.id
        FROM parsed_documents pd
        JOIN thesis_versions tv ON tv.id = pd.thesis_version_id
        WHERE tv.submission_id = %s
        ORDER BY pd.created_at DESC
        LIMIT 1
        """,
        (submission_id,),
    ).fetchone()
    if parsed_document is None:
        raise KeyError(submission_id)

    reference_rows = connection.execute(
        """
        SELECT
          id,
          parsed_document_id,
          thesis_version_id,
          raw_text,
          title,
          authors_text,
          publication_year,
          doi
        FROM document_references
        WHERE parsed_document_id = %s
        ORDER BY bibliography_index ASC
        """,
        (parsed_document["id"],),
    ).fetchall()

    client = CrossrefClient()
    verification_ids: list[str] = []
    for reference in reference_rows:
        lookup = _lookup_reference(connection, client, reference)
        result = _assess_crossref_match(reference, lookup)
        verification_ids.append(_record_verification(connection, reference, result))

    return ReferenceVerificationBatch(
        submission_id=submission_id,
        parsed_document_id=parsed_document["id"],
        verifications=[_get_verification(connection, verification_id) for verification_id in verification_ids],
    )


def _lookup_reference(connection: Connection, client: CrossrefClient, reference: dict) -> CrossrefLookup:
    if reference["doi"]:
        lookup_key = f"doi:{normalize_doi(reference['doi'])}"
        cached = _get_cached_lookup(connection, lookup_key)
        if cached:
            return cached
        lookup = client.lookup_by_doi(reference["doi"])
    else:
        compact = " ".join(reference["raw_text"].split())
        lookup_key = f"bibliographic:{compact.lower()}"
        cached = _get_cached_lookup(connection, lookup_key)
        if cached:
            return cached
        lookup = client.lookup_by_bibliographic_text(reference["raw_text"])

    _store_lookup(connection, lookup)
    return lookup


def _record_verification(
    connection: Connection,
    reference: dict,
    result: ReferenceVerificationResult,
) -> str:
    verification_id = _new_id()
    lookup = result.lookup
    work = lookup.work
    cache_id = _cache_id_for_lookup(connection, lookup.lookup_key)

    with connection.transaction():
        connection.execute(
            """
            INSERT INTO reference_verifications (
              id,
              reference_id,
              parsed_document_id,
              thesis_version_id,
              source,
              lookup_cache_id,
              status,
              matched_doi,
              matched_title,
              matched_authors_text,
              matched_publication_year,
              matched_venue,
              confidence,
              match_explanation,
              uncertainty_flags,
              evidence_json
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
            """,
            (
                verification_id,
                reference["id"],
                reference["parsed_document_id"],
                reference["thesis_version_id"],
                result.source,
                cache_id,
                result.status,
                work.doi if work else None,
                work.title if work else None,
                work.authors_text if work else None,
                work.publication_year if work else None,
                work.venue if work else None,
                result.confidence,
                result.explanation,
                json.dumps(result.uncertainty_flags),
                json.dumps(result.evidence_json),
            ),
        )
        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            )
            VALUES (%s, NULL, 'reference_verification', %s, 'verified_with_crossref', %s::jsonb)
            """,
            (
                _new_id(),
                verification_id,
                json.dumps(
                    {
                        "reference_id": reference["id"],
                        "source": result.source,
                        "status": result.status,
                        "confidence": result.confidence,
                        "uncertainty_flags": result.uncertainty_flags,
                    }
                ),
            ),
        )

    return verification_id


def _get_cached_lookup(connection: Connection, lookup_key: str) -> CrossrefLookup | None:
    row = connection.execute(
        """
        SELECT lookup_key, lookup_type, request_url, status_code, response_json, error_message
        FROM crossref_lookup_cache
        WHERE lookup_key = %s
        """,
        (lookup_key,),
    ).fetchone()
    if row is None:
        return None
    payload = row["response_json"]
    return CrossrefLookup(
        lookup_key=row["lookup_key"],
        lookup_type=row["lookup_type"],
        request_url=row["request_url"],
        status_code=row["status_code"],
        response_json=payload,
        error_message=row["error_message"],
        work=_work_from_cached_payload(payload, row["lookup_type"]),
    )


def _store_lookup(connection: Connection, lookup: CrossrefLookup) -> None:
    connection.execute(
        """
        INSERT INTO crossref_lookup_cache (
          id,
          lookup_key,
          lookup_type,
          request_url,
          status_code,
          response_json,
          error_message
        )
        VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s)
        ON CONFLICT (lookup_key)
        DO UPDATE SET
          status_code = EXCLUDED.status_code,
          response_json = EXCLUDED.response_json,
          error_message = EXCLUDED.error_message,
          last_seen_at = NOW()
        """,
        (
            _new_id(),
            lookup.lookup_key,
            lookup.lookup_type,
            lookup.request_url,
            lookup.status_code,
            json.dumps(lookup.response_json),
            lookup.error_message,
        ),
    )


def _cache_id_for_lookup(connection: Connection, lookup_key: str) -> str | None:
    row = connection.execute(
        "SELECT id FROM crossref_lookup_cache WHERE lookup_key = %s",
        (lookup_key,),
    ).fetchone()
    return row["id"] if row else None


def _get_verification(connection: Connection, verification_id: str) -> ReferenceVerificationDetail:
    row = connection.execute(
        """
        SELECT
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
        WHERE id = %s
        """,
        (verification_id,),
    ).fetchone()
    return ReferenceVerificationDetail(**row)


def _work_from_cached_payload(payload: dict, lookup_type: str) -> CrossrefWork | None:
    from app.services.references.crossref import _extract_work

    return _extract_work(payload, lookup_type)


def _assess_crossref_match(reference: dict, lookup: CrossrefLookup) -> ReferenceVerificationResult:
    flags: list[str] = []
    match_features = _empty_match_features(reference, lookup.work)

    if lookup.error_message:
        return ReferenceVerificationResult(
            source="crossref",
            lookup=lookup,
            status="lookup_failed",
            confidence=0.0,
            explanation=lookup.error_message,
            uncertainty_flags=["crossref_lookup_failed"],
            evidence_json=_verification_evidence(lookup, match_features),
        )
    if lookup.work is None:
        return ReferenceVerificationResult(
            source="crossref",
            lookup=lookup,
            status="not_found",
            confidence=0.0,
            explanation="No Crossref work matched this reference.",
            uncertainty_flags=["crossref_not_found"],
            evidence_json=_verification_evidence(lookup, match_features),
        )

    work = lookup.work
    doi_matches = bool(
        reference["doi"]
        and work.doi
        and normalize_doi(reference["doi"]) == normalize_doi(work.doi)
    )
    title_score = title_similarity(reference["title"], work.title)
    author_score = author_overlap(reference["authors_text"], work.authors_text)
    year_matches = bool(
        reference["publication_year"]
        and work.publication_year == reference["publication_year"]
    )
    year_conflicts = bool(
        reference["publication_year"]
        and work.publication_year
        and work.publication_year != reference["publication_year"]
    )

    confidence = 0.1
    if doi_matches:
        confidence += 0.62
    confidence += title_score * 0.22
    confidence += author_score * 0.08
    if year_matches:
        confidence += 0.08
    if year_conflicts:
        confidence -= 0.2
        flags.append("publication_year_conflict")
    if reference["doi"] and not doi_matches:
        flags.append("doi_conflict")

    confidence = round(max(0.0, min(confidence, 0.99)), 3)
    match_features = {
        "doi_match": doi_matches,
        "title_similarity": round(title_score, 3),
        "author_overlap": round(author_score, 3),
        "publication_year_match": year_matches,
        "publication_year_conflict": year_conflicts,
        "lookup_type": lookup.lookup_type,
    }

    if "doi_conflict" in flags or "publication_year_conflict" in flags:
        status = "conflict"
        explanation = "Crossref metadata conflicts with extracted reference metadata."
    elif confidence >= 0.82:
        status = "verified"
        explanation = "Crossref metadata strongly matches the extracted reference."
    elif confidence >= 0.45:
        status = "uncertain"
        flags.append("low_match_confidence")
        explanation = "Crossref returned a possible match, but confidence is not high enough for automatic approval."
    else:
        status = "uncertain"
        flags.append("weak_crossref_match")
        explanation = "Crossref returned metadata, but the extracted reference only weakly matches it."

    return ReferenceVerificationResult(
        source="crossref",
        lookup=lookup,
        status=status,
        confidence=confidence,
        explanation=explanation,
        uncertainty_flags=flags,
        evidence_json=_verification_evidence(lookup, match_features),
    )


def _verification_evidence(lookup: CrossrefLookup, match_features: dict) -> dict:
    return {
        "module": "reference_verification",
        "source": "crossref",
        "lookup_key": lookup.lookup_key,
        "lookup_type": lookup.lookup_type,
        "request_url": lookup.request_url,
        "status_code": lookup.status_code,
        "match_features": match_features,
        "matched_metadata": _work_metadata(lookup.work),
        "error_message": lookup.error_message,
    }


def _work_metadata(work: CrossrefWork | None) -> dict:
    if work is None:
        return {}
    return {
        "doi": work.doi,
        "title": work.title,
        "authors_text": work.authors_text,
        "publication_year": work.publication_year,
        "venue": work.venue,
    }


def _empty_match_features(reference: dict, work: CrossrefWork | None) -> dict:
    return {
        "doi_match": False,
        "title_similarity": 0.0,
        "author_overlap": 0.0,
        "publication_year_match": False,
        "publication_year_conflict": bool(reference.get("publication_year") and work and work.publication_year),
        "lookup_type": None,
    }
