import json
import logging
import re
from dataclasses import dataclass
from uuid import uuid4

from psycopg import Connection

from app.schemas.claims import (
    ClaimAnalysisRunDetail,
    ClaimDetail,
    ClaimEvidenceDetail,
    SubmissionClaimAnalysis,
)
from app.core.config import settings
from app.services.claims.ai_provider import PROMPT_VERSION, assess_claim_evidence
from app.services.ai_settings import load_runtime_ai_config
from app.services.claims.grounding import grounding_available, retrieve_ingested_evidence

logger = logging.getLogger("verilearn.claim_analysis")

ANALYZER_NAME = "local-claim-evidence-analyzer"
ANALYZER_VERSION = "1.0.0"
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_CITATION = re.compile(r"\((?:[^()]*(?:19|20)\d{2}[^()]*)\)|\b[A-Z][A-Za-z'.-]+(?: et al\.)?\s*\((?:19|20)\d{2}\)")
_QUANTITATIVE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|percent|times|participants?|samples?|cases?)?\b", re.I)
_CAUSAL = re.compile(r"\b(?:causes?|leads? to|results? in|because|therefore|consequently|affects?|influences?)\b", re.I)
_COMPARATIVE = re.compile(r"\b(?:more|less|higher|lower|better|worse|than|compared with|significantly)\b", re.I)
_NEGATION = re.compile(r"\b(?:no|not|never|neither|doesn't|didn't|cannot|can't)\b", re.I)
_WORD = re.compile(r"[a-z][a-z0-9'-]+", re.I)
_STOPWORDS = {"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "was", "were", "that", "this", "for", "with", "on", "by", "as"}


@dataclass
class ExtractedClaim:
    text: str
    paragraph_index: int
    sentence_index: int
    claim_type: str
    confidence: float
    consistency: str = "consistent"


def _new_id() -> str:
    return str(uuid4())


def analyze_claims(
    connection: Connection,
    submission_id: str,
    *,
    actor_user_id: str | None = None,
) -> ClaimAnalysisRunDetail:
    parsed = connection.execute(
        """
        SELECT pd.id, pd.thesis_version_id, pd.extracted_text
        FROM submissions s
        JOIN parsed_documents pd ON pd.thesis_version_id = s.current_version_id
        WHERE s.id = %s AND pd.status <> 'failed'
        ORDER BY pd.created_at DESC LIMIT 1
        """,
        (submission_id,),
    ).fetchone()
    if parsed is None:
        raise KeyError(submission_id)

    citations = connection.execute(
        "SELECT id, raw_text, normalized_text, context_text, paragraph_index FROM citations WHERE parsed_document_id = %s ORDER BY paragraph_index",
        (parsed["id"],),
    ).fetchall()
    references = connection.execute(
        """
        SELECT dr.id, dr.raw_text, dr.authors_text, dr.publication_year, dr.doi,
               rv.status AS verification_status, rv.confidence AS verification_confidence,
               rv.match_explanation, rv.uncertainty_flags AS verification_flags
        FROM document_references dr
        LEFT JOIN LATERAL (
          -- Crossref only. The branching in _reference_evidence tests for
          -- `verified` and `conflict`, which are Crossref outcomes; an
          -- ai_plausibility row matches neither, so letting one through here
          -- silently downgraded a verified reference to "unverified" - and
          -- rubric relevance reads this analysis, so it reached the score.
          -- The two sources are written in one transaction and share a
          -- created_at to the microsecond, so the id tiebreak is what makes
          -- this deterministic rather than a coin flip.
          SELECT status, confidence, match_explanation, uncertainty_flags
          FROM reference_verifications
          WHERE reference_id = dr.id AND source = 'crossref'
          ORDER BY created_at DESC, id DESC LIMIT 1
        ) rv ON TRUE
        WHERE dr.parsed_document_id = %s ORDER BY dr.bibliography_index
        """,
        (parsed["id"],),
    ).fetchall()

    # Reference DOIs key the vault lookup, replacing the old database link table.
    doi_by_reference_id = {row["id"]: row["doi"] for row in references}

    extracted = _extract_claims(parsed["extracted_text"])
    _mark_possible_conflicts(extracted)
    run_id = _new_id()
    stored: list[tuple[str, ExtractedClaim, dict]] = []
    supported_count = 0
    review_count = 0

    for claim in extracted:
        evidence = _align_evidence(claim, citations, references)
        excerpts = retrieve_ingested_evidence(
            claim.text, doi_by_reference_id.get(evidence["reference_id"])
        )
        evidence["evidence_json"]["ingested_paper_excerpts"] = excerpts
        if not excerpts:
            evidence["uncertainty_flags"].append("no_ingested_paper_evidence")
            if evidence["support_status"] == "supported":
                evidence["support_status"] = "unverified"
                evidence["factuality_status"] = "not_checked"
                evidence["explanation"] += " No relevant ingested-paper text was available for grounded verification."
        claim_id = _new_id()
        stored.append((claim_id, claim, evidence))
        if evidence["support_status"] == "supported":
            supported_count += 1
        if evidence["support_status"] != "supported" or claim.consistency == "possible_conflict":
            review_count += 1

    ai_config = load_runtime_ai_config(connection)
    ai_used = False
    ai_error: str | None = None
    grounded = [item for item in stored if item[2]["evidence_json"]["ingested_paper_excerpts"]]
    budget = max(1, settings.ai_claim_max_claims)
    selected = _prioritise_for_ai(grounded)[:budget]
    ai_skipped = len(grounded) - len(selected)
    if ai_config.is_ready and selected:
        for offset in range(0, len(selected), max(1, settings.ai_claim_batch_size)):
            batch = selected[offset:offset + max(1, settings.ai_claim_batch_size)]
            used, error = _assess_claim_batch(batch, ai_config, connection)
            ai_used = ai_used or used
            ai_error = ai_error or error

    supported_count = sum(evidence["support_status"] == "supported" for _, _, evidence in stored)
    review_count = sum(
        evidence["support_status"] != "supported"
        or claim.consistency == "possible_conflict"
        or "ai_requires_human_review" in evidence["uncertainty_flags"]
        for _, claim, evidence in stored
    )

    run_flags: list[str] = []
    if not extracted:
        run_flags.append("no_claims_detected")
    # Two different empty results, reported as two different findings. A detached
    # vault means nothing was searched; an attached vault that returned nothing
    # means this corpus holds no evidence bearing on these claims - which is
    # itself worth telling a supervisor rather than leaving as silence.
    if stored and not grounded:
        run_flags.append(
            "vault_not_attached" if not grounding_available() else "no_grounding_evidence_found"
        )
    if review_count:
        run_flags.append("claims_require_human_review")
    if ai_config.enabled and not ai_config.is_ready:
        run_flags.append("ai_provider_not_configured")
    if ai_skipped and ai_config.is_ready:
        # Never let a budget cap read as "these claims were fine". The skipped
        # claims keep their deterministic result and stay review-worthy.
        run_flags.extend(["ai_assessment_capped", "claims_require_human_review"])
    if ai_error:
        run_flags.extend(["ai_analysis_unavailable", "claims_require_human_review"])
        review_count = len(stored)
    status = "completed_with_uncertainty" if run_flags else "completed"

    with connection.transaction():
        connection.execute(
            """
            INSERT INTO claim_analysis_runs
              (id, parsed_document_id, thesis_version_id, analyzer_name, analyzer_version,
               status, claim_count, supported_count, review_required_count, uncertainty_flags)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
            """,
            (run_id, parsed["id"], parsed["thesis_version_id"],
             "hybrid-claim-evidence-analyzer" if ai_used else ANALYZER_NAME, ANALYZER_VERSION,
             status, len(stored), supported_count, review_count, json.dumps(run_flags)),
        )
        for claim_id, claim, evidence in stored:
            claim_flags = ["possible_logical_conflict"] if claim.consistency == "possible_conflict" else []
            argument_strength = _argument_strength(claim, evidence)
            connection.execute(
                """
                INSERT INTO claims
                  (id, claim_analysis_run_id, parsed_document_id, thesis_version_id, claim_text,
                   paragraph_index, sentence_index, claim_type, extraction_confidence,
                   logical_consistency_status, argument_strength, uncertainty_flags)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (claim_id, run_id, parsed["id"], parsed["thesis_version_id"], claim.text,
                 claim.paragraph_index, claim.sentence_index, claim.claim_type, claim.confidence,
                 claim.consistency, argument_strength, json.dumps(claim_flags)),
            )
            connection.execute(
                """
                INSERT INTO claim_evidence_results
                  (id, claim_id, citation_id, reference_id, alignment_score, support_status,
                   factuality_status, verification_status, verification_confidence, explanation,
                   evidence_json, uncertainty_flags)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                """,
                (_new_id(), claim_id, evidence["citation_id"], evidence["reference_id"],
                 evidence["alignment_score"], evidence["support_status"], evidence["factuality_status"],
                 evidence["verification_status"], evidence["verification_confidence"], evidence["explanation"],
                 json.dumps(evidence["evidence_json"]), json.dumps(evidence["uncertainty_flags"])),
            )
        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            )
            VALUES (%s, %s, 'claim_analysis_run', %s, 'claims_analyzed', %s::jsonb)
            """,
            (_new_id(), actor_user_id, run_id, json.dumps({
                "submission_id": submission_id, "parsed_document_id": parsed["id"],
                "claim_count": len(stored), "review_required_count": review_count,
                "analyzer_version": ANALYZER_VERSION,
                "ai_used": ai_used, "ai_provider": ai_config.provider if ai_used else None,
                "ai_model": ai_config.model if ai_used else None,
                "ai_prompt_version": PROMPT_VERSION if ai_used else None, "ai_error_type": ai_error,
            })),
        )
    return _get_run(connection, run_id)


def _assess_claim_batch(batch: list[tuple[str, ExtractedClaim, dict]], config, connection) -> tuple[bool, str | None]:
    """Retry malformed structured output in smaller batches, preserving good results."""
    items = [
        {
            "item_index": index,
            "claim": claim.text,
            "citation": evidence["evidence_json"].get("citation_text"),
            "reference": evidence["evidence_json"].get("reference_text"),
            "verification_status": evidence["verification_status"],
            "verification_confidence": evidence["verification_confidence"],
            "ingested_paper_excerpts": evidence["evidence_json"]["ingested_paper_excerpts"],
        }
        for index, (_, claim, evidence) in enumerate(batch)
    ]
    try:
        assessments = assess_claim_evidence(items, config, connection)
    except ValueError as exc:
        if len(batch) > 1:
            midpoint = len(batch) // 2
            left_used, left_error = _assess_claim_batch(batch[:midpoint], config, connection)
            right_used, right_error = _assess_claim_batch(batch[midpoint:], config, connection)
            return left_used or right_used, left_error or right_error
        error = type(exc).__name__
    except Exception as exc:  # provider failure must not discard deterministic analysis
        error = type(exc).__name__
    else:
        for (_, _, evidence), assessment in zip(batch, assessments, strict=True):
            _merge_ai_assessment(evidence, assessment, config.provider, config.model)
        return True, None

    logger.warning("Claim AI assessment unavailable for %d item(s): %s", len(batch), error)
    for _, _, evidence in batch:
        evidence["uncertainty_flags"].append("ai_assessment_unavailable")
    return False, error


def get_submission_claim_analyses(connection: Connection, submission_id: str) -> SubmissionClaimAnalysis:
    exists = connection.execute("SELECT 1 FROM submissions WHERE id = %s", (submission_id,)).fetchone()
    if exists is None:
        raise KeyError(submission_id)
    rows = connection.execute(
        """
        SELECT car.id FROM claim_analysis_runs car
        JOIN thesis_versions tv ON tv.id = car.thesis_version_id
        WHERE tv.submission_id = %s ORDER BY car.created_at DESC
        """,
        (submission_id,),
    ).fetchall()
    return SubmissionClaimAnalysis(submission_id=submission_id, analyses=[_get_run(connection, row["id"]) for row in rows])


def get_latest_claim_analysis(
    connection: Connection, parsed_document_id: str
) -> ClaimAnalysisRunDetail | None:
    row = connection.execute(
        "SELECT id FROM claim_analysis_runs WHERE parsed_document_id = %s ORDER BY created_at DESC LIMIT 1",
        (parsed_document_id,),
    ).fetchone()
    return _get_run(connection, row["id"]) if row else None


def _extract_claims(text: str) -> list[ExtractedClaim]:
    body = re.split(r"\n\s*(?:references|bibliography|reference list|works cited)\s*\n", text, maxsplit=1, flags=re.I)[0]
    claims: list[ExtractedClaim] = []
    sentence_index = 0
    for paragraph_index, paragraph in enumerate(part for part in re.split(r"\n\s*\n", body) if part.strip()):
        for sentence in _SENTENCE_SPLIT.split(paragraph.strip()):
            clean = sentence.strip()
            words = _WORD.findall(clean)
            if len(words) < 6 or clean.endswith(":"):
                continue
            # A heading is a label, not an assertion, and headings survive into
            # the extracted text with their markers already stripped - so the
            # only signal left is that prose ends in terminal punctuation and a
            # heading does not. Without this a title like "Supervisor Workload
            # Modelling in Postgraduate Programmes" is scored as an unsupported
            # claim and a supervisor is asked to judge it.
            #
            # Conservative on purpose: a sentence carrying a citation is kept
            # whatever it ends with, because a lost full stop must not drop a
            # real claim.
            if not clean.endswith((".", "!", "?")) and not _CITATION.search(clean):
                continue
            claim_type = "quantitative" if _QUANTITATIVE.search(clean) else "causal" if _CAUSAL.search(clean) else "comparative" if _COMPARATIVE.search(clean) else "factual"
            confidence = 0.9 if _CITATION.search(clean) else 0.76
            claims.append(ExtractedClaim(clean, paragraph_index, sentence_index, claim_type, confidence))
            sentence_index += 1
            if len(claims) >= 500:
                return claims
    return claims


def _align_evidence(claim: ExtractedClaim, citations: list[dict], references: list[dict]) -> dict:
    citation = next((item for item in citations if item["paragraph_index"] == claim.paragraph_index and item["raw_text"] in claim.text), None)
    if citation is None:
        return _evidence(None, None, 0.0, "unsupported", "not_checked",
                         "No in-text citation was aligned with this claim; supervisor review is required.",
                         ["claim_without_citation"])
    reference = _match_reference(citation, references)
    if reference is None:
        return _evidence(citation, None, 0.45, "partially_supported", "uncertain",
                         "A citation is present, but no bibliography reference could be aligned reliably.",
                         ["citation_without_aligned_reference"])
    status = reference["verification_status"]
    confidence = float(reference["verification_confidence"] or 0.0)
    if status == "verified" and confidence >= 0.82:
        return _evidence(citation, reference, round(0.7 + confidence * 0.3, 3), "supported", "corroborated",
                         "The claim has an aligned citation and a high-confidence verified reference.", [])
    if status == "conflict":
        return _evidence(citation, reference, 0.6, "unsupported", "conflicting",
                         "The aligned reference conflicts with external metadata and requires expert validation.",
                         ["conflicting_reference_evidence", *(reference["verification_flags"] or [])])
    return _evidence(citation, reference, round(0.45 + confidence * 0.3, 3), "partially_supported", "uncertain",
                     "Citation and bibliography alignment exists, but external verification is incomplete or uncertain.",
                     ["unverified_reference_evidence"])


def _evidence(citation: dict | None, reference: dict | None, alignment: float, support: str,
              factuality: str, explanation: str, flags: list[str]) -> dict:
    return {
        "citation_id": citation["id"] if citation else None,
        "reference_id": reference["id"] if reference else None,
        "alignment_score": alignment,
        "support_status": support,
        "factuality_status": factuality,
        "verification_status": reference["verification_status"] if reference else None,
        "verification_confidence": float(reference["verification_confidence"]) if reference and reference["verification_confidence"] is not None else None,
        "explanation": explanation,
        "evidence_json": {"citation_text": citation["raw_text"] if citation else None,
                          "reference_text": reference["raw_text"] if reference else None},
        "uncertainty_flags": list(dict.fromkeys(flags)),
    }


def _match_reference(citation: dict, references: list[dict]) -> dict | None:
    normalized = citation["normalized_text"].lower()
    years = re.findall(r"(?:19|20)\d{2}", normalized)
    surname = next((word for word in _WORD.findall(normalized) if len(word) > 2 and word not in {"and", "etal"}), None)
    candidates = [ref for ref in references if (not years or str(ref["publication_year"]) in years)]
    if surname:
        surname_matches = [ref for ref in candidates if surname in (ref["authors_text"] or "").lower()]
        if surname_matches:
            return surname_matches[0]
    return candidates[0] if len(candidates) == 1 else None


def _mark_possible_conflicts(claims: list[ExtractedClaim]) -> None:
    for index, left in enumerate(claims):
        left_terms = _terms(left.text)
        for right in claims[index + 1:]:
            right_terms = _terms(right.text)
            union = left_terms | right_terms
            similarity = len(left_terms & right_terms) / len(union) if union else 0
            if similarity >= 0.55 and bool(_NEGATION.search(left.text)) != bool(_NEGATION.search(right.text)):
                left.consistency = right.consistency = "possible_conflict"


def _terms(text: str) -> set[str]:
    return {word.lower() for word in _WORD.findall(_CITATION.sub("", text)) if len(word) > 2 and word.lower() not in _STOPWORDS}


def _argument_strength(claim: ExtractedClaim, evidence: dict) -> float:
    base = {"supported": 0.9, "partially_supported": 0.55, "unsupported": 0.2, "unverified": 0.35}[evidence["support_status"]]
    if claim.consistency == "possible_conflict":
        base -= 0.25
    return round(max(0.0, min(base, 1.0)), 3)


def _prioritise_for_ai(grounded: list) -> list:
    """Order grounded claims by how much a second opinion would add.

    A model opinion costs a CLI round trip, so the budget goes where the
    deterministic analyzer is least certain: claims it could not support, then
    claims that look internally contradictory, then the rest. Sorting rather than
    filtering means a small thesis still gets every claim assessed.
    """

    def rank(item) -> tuple[int, int, int]:
        _, claim, evidence = item
        unsupported = 0 if evidence["support_status"] != "supported" else 1
        conflicted = 0 if claim.consistency == "possible_conflict" else 1
        return (unsupported, conflicted, claim.paragraph_index)

    return sorted(grounded, key=rank)


def _merge_ai_assessment(evidence: dict, assessment, provider: str = "claude_cli", model: str | None = None) -> None:
    """Attach AI evidence without allowing it to erase deterministic uncertainty."""
    evidence["evidence_json"]["ai_assessment"] = {
        "provider": provider, "model": model or settings.claude_cli_model,
        "prompt_version": PROMPT_VERSION, **assessment.model_dump(exclude={"item_index"}),
    }
    available_ids = {item["evidence_id"] for item in evidence["evidence_json"].get("ingested_paper_excerpts", [])}
    if not set(assessment.evidence_ids).issubset(available_ids):
        evidence["uncertainty_flags"].append("ai_invalid_evidence_citation")
        evidence["support_status"] = "unverified"
        evidence["factuality_status"] = "conflicting"
    if assessment.requires_human_review or assessment.confidence < 0.82:
        evidence["uncertainty_flags"].append("ai_requires_human_review")
    if assessment.support_status != evidence["support_status"]:
        evidence["uncertainty_flags"].append("ai_deterministic_conflict")
        evidence["support_status"] = "unverified"
        evidence["factuality_status"] = "conflicting"
        evidence["explanation"] += " AI and deterministic signals conflict; supervisor review is required."
    evidence["uncertainty_flags"] = list(dict.fromkeys(evidence["uncertainty_flags"]))


def _get_run(connection: Connection, run_id: str) -> ClaimAnalysisRunDetail:
    run = connection.execute("SELECT * FROM claim_analysis_runs WHERE id = %s", (run_id,)).fetchone()
    claim_rows = connection.execute("SELECT * FROM claims WHERE claim_analysis_run_id = %s ORDER BY paragraph_index, sentence_index", (run_id,)).fetchall()
    claims = []
    for row in claim_rows:
        evidence_rows = connection.execute("SELECT * FROM claim_evidence_results WHERE claim_id = %s ORDER BY created_at", (row["id"],)).fetchall()
        claims.append(ClaimDetail(
            id=row["id"], claim_text=row["claim_text"], paragraph_index=row["paragraph_index"],
            sentence_index=row["sentence_index"], claim_type=row["claim_type"],
            extraction_confidence=row["extraction_confidence"], logical_consistency_status=row["logical_consistency_status"],
            argument_strength=row["argument_strength"], uncertainty_flags=row["uncertainty_flags"],
            created_at=row["created_at"], evidence=[ClaimEvidenceDetail(**evidence) for evidence in evidence_rows],
        ))
    return ClaimAnalysisRunDetail(
        id=run["id"], parsed_document_id=run["parsed_document_id"], thesis_version_id=run["thesis_version_id"],
        analyzer_name=run["analyzer_name"], analyzer_version=run["analyzer_version"], status=run["status"],
        claim_count=run["claim_count"], supported_count=run["supported_count"],
        review_required_count=run["review_required_count"], uncertainty_flags=run["uncertainty_flags"],
        created_at=run["created_at"], claims=claims,
    )
