import json
from uuid import uuid4

from psycopg import Connection

from app.schemas.analysis import ReferenceVerificationBatch, ReferenceVerificationDetail
from app.services.references.crossref import (
    CrossrefClient,
    CrossrefLookup,
    CrossrefWork,
    normalize_doi,
)
from app.services.references.crawler import AIReferenceCrawler, ReferenceCrawlResult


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
    crawler = AIReferenceCrawler()
    verification_ids: list[str] = []
    for reference in reference_rows:
        lookup = _lookup_reference(connection, client, reference)
        crawl_result = crawler.crawl(reference, lookup)
        verification_ids.append(_record_verification(connection, reference, crawl_result))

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
    crawl_result: ReferenceCrawlResult,
) -> str:
    verification_id = _new_id()
    lookup = crawl_result.lookup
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
                crawl_result.source,
                cache_id,
                crawl_result.status,
                work.doi if work else None,
                work.title if work else None,
                work.authors_text if work else None,
                work.publication_year if work else None,
                work.venue if work else None,
                crawl_result.confidence,
                crawl_result.explanation,
                json.dumps(crawl_result.uncertainty_flags),
                json.dumps(crawl_result.evidence_json),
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
                        "crawler_module": "ai_reference_crawler",
                        "status": crawl_result.status,
                        "confidence": crawl_result.confidence,
                        "indexed_sources": crawl_result.indexed_sources,
                        "uncertainty_flags": crawl_result.uncertainty_flags,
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
