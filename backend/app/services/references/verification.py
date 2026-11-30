import json
import re
import logging
from dataclasses import dataclass
from uuid import uuid4

from psycopg import Connection

from app.core.config import settings
from app.schemas.analysis import ReferenceVerificationBatch, ReferenceVerificationDetail
from app.services.ai_settings import RuntimeAIConfig, load_runtime_ai_config
from app.services.claims.grounding import retrieve_ingested_evidence
from app.services.references.ai_plausibility import (
    PROMPT_VERSION as PLAUSIBILITY_PROMPT_VERSION,
)
from app.services.references.ai_plausibility import (
    PlausibilityAssessment,
    assess_reference_plausibility,
)
from app.services.references.crossref import (
    CrossrefClient,
    CrossrefLookup,
    CrossrefWork,
    author_overlap,
    normalize_doi,
    title_similarity,
)

logger = logging.getLogger("verilearn.reference_verification")


@dataclass(frozen=True)
class ReferenceVerificationResult:
    source: str
    # None for assessments that never perform a Crossref lookup, such as the
    # AI plausibility pass.
    lookup: CrossrefLookup | None
    status: str
    confidence: float
    explanation: str
    uncertainty_flags: list[str]
    evidence_json: dict


def _new_id() -> str:
    return str(uuid4())


def verify_references_for_submission(
    connection: Connection,
    submission_id: str,
    *,
    actor_user_id: str | None = None,
) -> ReferenceVerificationBatch:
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
        verification_ids.append(_record_verification(connection, reference, result, actor_user_id))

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
    actor_user_id: str | None = None,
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
            VALUES (%s, %s, 'reference_verification', %s, 'verified_with_crossref', %s::jsonb)
            """,
            (
                _new_id(),
                actor_user_id,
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


#: Below this, Crossref's best answer to a text search is some other work, and
#: a year or DOI difference against it says nothing about the student's source.
SAME_WORK_TITLE_SIMILARITY = 0.85
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
_WEB_MARKERS = re.compile(r"available at|\[online\]|retrieved from|accessed|\(n\.d\.\)", re.IGNORECASE)


def is_web_resource(reference: dict) -> bool:
    """Documentation, product pages and other web sources Crossref does not index.

    A URL and no DOI, written in the usual web-citation style. A journal article
    that happens to include a publisher link still goes through Crossref first.
    """
    if reference.get("doi"):
        return False
    raw = reference.get("raw_text") or ""
    return bool(_URL.search(raw)) and bool(_WEB_MARKERS.search(raw) or not reference.get("publication_year"))


def _assess_crossref_match(reference: dict, lookup: CrossrefLookup) -> ReferenceVerificationResult:
    result = _assess_crossref_lookup(reference, lookup)
    if result.status != "verified" and is_web_resource(reference):
        # Crossref registers scholarly works, not websites: its absence here is
        # expected and is not evidence against the student. The AI plausibility
        # check and the supervisor judge these sources instead.
        return ReferenceVerificationResult(
            source="crossref",
            lookup=lookup,
            status="not_found",
            confidence=0.0,
            explanation="Web or software documentation; Crossref does not index these, so it was not matched.",
            uncertainty_flags=["web_resource_not_indexed"],
            evidence_json=result.evidence_json,
        )
    return result


def _assess_crossref_lookup(reference: dict, lookup: CrossrefLookup) -> ReferenceVerificationResult:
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
    # A conflict needs the record to be the same work. Crossref always returns
    # its nearest record to a text search, so without a DOI or a near-identical
    # title a year difference only shows the nearest record is a different work.
    same_work = doi_matches or title_score >= SAME_WORK_TITLE_SIMILARITY
    year_conflicts = bool(
        same_work
        and reference["publication_year"]
        and work.publication_year
        and work.publication_year != reference["publication_year"]
    )

    if not doi_matches and not reference["doi"] and title_score < 0.5:
        return ReferenceVerificationResult(
            source="crossref",
            lookup=lookup,
            status="not_found",
            confidence=0.0,
            explanation="Crossref's closest record is a different work, so this reference was not found there.",
            uncertainty_flags=["crossref_closest_match_is_different_work"],
            evidence_json=_verification_evidence(lookup, {**match_features, "title_similarity": round(title_score, 3)}),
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


# --------------------------------------------------------------------------
# AI plausibility pass
#
# Runs only on references Crossref did not confirm, and only ever adds a second
# record beside the Crossref one. Nothing here overwrites a prior verification.
# --------------------------------------------------------------------------

MAX_PLAUSIBILITY_REFERENCES = 60


def assess_unverified_references(
    connection: Connection,
    submission_id: str,
    *,
    actor_user_id: str | None = None,
) -> ReferenceVerificationBatch:
    """Ask the configured model whether unconfirmed references look like real works.

    Returns an empty batch when no reference needs the pass, or when no provider is
    configured — an unavailable optional check is not an error. When a provider is
    configured but fails, every candidate is recorded as `indeterminate` and flagged
    for human review, so the missing check stays visible in the audit trail rather
    than quietly disappearing.
    """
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

    # Only references whose most recent Crossref outcome was not a clean match.
    # A `verified` reference already has an authoritative record; asking a model to
    # second-guess it would add cost, noise, and a chance of contradicting Crossref.
    candidates = connection.execute(
        """
        SELECT dr.id, dr.parsed_document_id, dr.thesis_version_id, dr.raw_text,
               dr.title, dr.authors_text, dr.publication_year, dr.doi,
               crossref.status AS crossref_status,
               crossref.confidence AS crossref_confidence,
               crossref.match_explanation AS crossref_explanation,
               crossref.evidence_json AS crossref_evidence
        FROM document_references dr
        JOIN LATERAL (
          SELECT status, confidence, match_explanation, evidence_json
          FROM reference_verifications
          WHERE reference_id = dr.id AND source = 'crossref'
          ORDER BY created_at DESC LIMIT 1
        ) crossref ON TRUE
        WHERE dr.parsed_document_id = %s AND crossref.status <> 'verified'
        ORDER BY dr.bibliography_index ASC
        LIMIT %s
        """,
        (parsed_document["id"], MAX_PLAUSIBILITY_REFERENCES),
    ).fetchall()

    empty = ReferenceVerificationBatch(
        submission_id=submission_id,
        parsed_document_id=parsed_document["id"],
        verifications=[],
    )
    if not candidates:
        return empty

    config = load_runtime_ai_config(connection)
    if not config.is_ready:
        return empty

    prepared = [
        (reference, retrieve_ingested_evidence(reference["raw_text"], reference["doi"]))
        for reference in candidates
    ]

    verification_ids: list[str] = []
    batch_size = max(1, settings.ai_claim_batch_size)
    for offset in range(0, len(prepared), batch_size):
        batch = prepared[offset : offset + batch_size]
        items = [
            _build_plausibility_item(index, reference, excerpts)
            for index, (reference, excerpts) in enumerate(batch)
        ]
        try:
            assessments = assess_reference_plausibility(items, config, connection)
        except Exception as exc:  # provider failure must stay visible, never silent
            for reference, excerpts in batch:
                verification_ids.append(
                    _record_plausibility(
                        connection,
                        reference,
                        _unavailable_result(excerpts, type(exc).__name__, config),
                        actor_user_id,
                    )
                )
            continue
        for (reference, excerpts), assessment in zip(batch, assessments, strict=True):
            verification_ids.append(
                _record_plausibility(
                    connection,
                    reference,
                    _plausibility_result(assessment, excerpts, config),
                    actor_user_id,
                )
            )
            _escalate_to_council_if_unsettled(
                connection,
                submission_id=submission_id,
                reference=reference,
                excerpts=excerpts,
                assessment=assessment,
                config=config,
            )

    return ReferenceVerificationBatch(
        submission_id=submission_id,
        parsed_document_id=parsed_document["id"],
        verifications=[
            _get_verification(connection, verification_id) for verification_id in verification_ids
        ],
    )


def _build_plausibility_item(index: int, reference: dict, excerpts: list[dict]) -> dict:
    """Reference metadata only. No thesis body text and no student identity leave here."""
    crossref_evidence = reference["crossref_evidence"] or {}
    return {
        "item_index": index,
        "reference_text": reference["raw_text"],
        "parsed_title": reference["title"],
        "parsed_authors": reference["authors_text"],
        "parsed_year": reference["publication_year"],
        "parsed_doi": reference["doi"],
        "crossref_status": reference["crossref_status"],
        "crossref_confidence": float(reference["crossref_confidence"]),
        "crossref_explanation": reference["crossref_explanation"],
        "crossref_match_features": crossref_evidence.get("match_features"),
        "ingested_paper_excerpts": excerpts,
    }


def _plausibility_result(
    assessment: PlausibilityAssessment, excerpts: list[dict], config: RuntimeAIConfig
) -> ReferenceVerificationResult:
    flags = [f"ai_signal:{signal}" for signal in assessment.signals]
    # A fabrication call always reaches a human, whatever confidence the model reports.
    if assessment.assessment == "likely_fabricated":
        flags.extend(["possible_ai_hallucination", "requires_human_review"])
    elif assessment.requires_human_review:
        flags.append("requires_human_review")
    if not excerpts:
        flags.append("no_ingested_paper_evidence")

    return ReferenceVerificationResult(
        source="ai_plausibility",
        lookup=None,
        status=assessment.assessment,
        confidence=assessment.confidence,
        explanation=assessment.explanation,
        uncertainty_flags=flags,
        evidence_json={
            "module": "reference_ai_plausibility",
            "prompt_version": PLAUSIBILITY_PROMPT_VERSION,
            "provider": config.provider,
            "model": config.model,
            "signals": assessment.signals,
            "requires_human_review": assessment.requires_human_review,
            "cited_evidence_ids": assessment.evidence_ids,
            "ingested_paper_excerpts": excerpts,
        },
    )


def _unavailable_result(
    excerpts: list[dict], error_type: str, config: RuntimeAIConfig
) -> ReferenceVerificationResult:
    return ReferenceVerificationResult(
        source="ai_plausibility",
        lookup=None,
        status="indeterminate",
        confidence=0.0,
        explanation=(
            "The plausibility check could not run, so this reference has not been assessed "
            "for fabrication. A supervisor should review it manually."
        ),
        uncertainty_flags=["ai_plausibility_unavailable", "requires_human_review"],
        evidence_json={
            "module": "reference_ai_plausibility",
            "prompt_version": PLAUSIBILITY_PROMPT_VERSION,
            "provider": config.provider,
            "model": config.model,
            "error_type": error_type,
            "ingested_paper_excerpts": excerpts,
        },
    )


def _record_plausibility(
    connection: Connection,
    reference: dict,
    result: ReferenceVerificationResult,
    actor_user_id: str | None = None,
) -> str:
    verification_id = _new_id()
    with connection.transaction():
        connection.execute(
            """
            INSERT INTO reference_verifications (
              id, reference_id, parsed_document_id, thesis_version_id, source,
              lookup_cache_id, status, matched_doi, matched_title, matched_authors_text,
              matched_publication_year, matched_venue, confidence, match_explanation,
              uncertainty_flags, evidence_json
            )
            VALUES (%s, %s, %s, %s, %s, NULL, %s, NULL, NULL, NULL, NULL, NULL,
                    %s, %s, %s::jsonb, %s::jsonb)
            """,
            (
                verification_id,
                reference["id"],
                reference["parsed_document_id"],
                reference["thesis_version_id"],
                result.source,
                result.status,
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
            VALUES (%s, %s, 'reference_verification', %s,
                    'assessed_reference_plausibility', %s::jsonb)
            """,
            (
                _new_id(),
                actor_user_id,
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


def _escalation_reason(assessment) -> str | None:
    """Why a single model could not settle this reference, or None if it did.

    Only these cases are escalated. A deliberation is six model calls against
    one, so spending it where the ordinary check was confident would multiply
    the cost of every draft for no added judgement. These are the cases where
    the alternative is a supervisor deciding with nothing but "indeterminate"
    in front of them.
    """
    if assessment.assessment == "indeterminate":
        return "The automated check could not tell whether this source exists."
    if assessment.confidence < settings.council_escalation_confidence:
        return (
            "The automated check reported low confidence "
            f"({assessment.confidence:.2f})."
        )
    if assessment.assessment == "likely_fabricated":
        # Escalated despite being confident: this is the assertion with the
        # worst consequence if wrong, and the one a student is most likely to
        # contest. A second, adversarial reading is worth its cost here.
        return "The automated check called this source likely fabricated."
    return None


def _escalate_to_council_if_unsettled(
    connection,
    *,
    submission_id: str,
    reference: dict,
    excerpts: list[dict],
    assessment,
    config,
) -> None:
    """Ask THE_COUNCIL about a reference the ordinary check left unresolved.

    Advisory only: the deliberation is stored beside the assessment for the
    supervisor to read. Nothing here changes the recorded verification, the
    rubric score, or the routing decision - a council that could move those
    would be a second automated authority, which is exactly what this product
    refuses to build.

    Failures are swallowed. The reference has already been assessed and
    recorded; losing an advisory opinion must not lose the run.
    """
    if not settings.council_escalation_enabled:
        return
    reason = _escalation_reason(assessment)
    if reason is None:
        return

    try:
        from app.services.council import deliberate

        deliberate(
            connection,
            subject=reference.get("raw_text", "")[:400],
            question=(
                "Does this cited source exist as described, and what should a "
                "supervisor check before accepting it?"
            ),
            evidence={
                "reference": _build_plausibility_item(0, reference, excerpts),
                "automated_assessment": {
                    "verdict": assessment.assessment,
                    "confidence": assessment.confidence,
                    "signals": list(assessment.signals),
                    "explanation": assessment.explanation,
                },
            },
            escalation_reason=reason,
            config=config,
            submission_id=submission_id,
            reference_id=reference["id"],
        )
    except Exception:  # noqa: BLE001 - see docstring
        logger.exception(
            "Council escalation failed for reference %s", reference.get("id")
        )
