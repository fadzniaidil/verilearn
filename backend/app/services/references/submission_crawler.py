"""External-crawl suggestions for references Crossref could not verify.

The crawler only records evidence candidates for a supervisor. It never treats a
candidate as a confirmed source and never writes into the externally owned
Second Brain vault.
"""

import asyncio
import json
from difflib import SequenceMatcher
from urllib.parse import quote_plus
from uuid import uuid4

from psycopg import Connection

from app.core.config import settings
from app.services.references.crawler_sources import (
    ArxivCrawlerService,
    CrawlerCrossrefService,
    GoogleScholarCrawlerService,
    IEEECrawlerService,
    OpenAlexCrawlerService,
    ScopusCrawlerService,
    SpringerCrawlerService,
    classify_full_text_copy,
)

MIN_CANDIDATE_MATCH_CONFIDENCE = 0.72
RESULTS_PER_SOURCE = 3


def _active_sources() -> list:
    """Keyless sources always; keyed publisher indexes only once configured.

    An unconfigured keyed source would return nothing anyway, but leaving it
    out keeps `candidate_count_checked` honest about what was actually asked.
    """
    sources = [CrawlerCrossrefService.search_citation, OpenAlexCrawlerService.search, ArxivCrawlerService.search]
    keyed = (
        (settings.ieee_xplore_api_key, IEEECrawlerService.search),
        (settings.springer_api_key, SpringerCrawlerService.search),
        (settings.scopus_api_key, ScopusCrawlerService.search),
        (settings.serpapi_api_key, GoogleScholarCrawlerService.search),
    )
    return sources + [search for key, search in keyed if key]


def _similarity(reference_title: str | None, candidate_title: str | None) -> float:
    if not reference_title or not candidate_title:
        return 0.0
    return SequenceMatcher(None, reference_title.lower(), candidate_title.lower()).ratio()


def _public_record_url(candidate: dict) -> str | None:
    """Return a browsable metadata record, never a direct PDF/data download.

    A DOI may resolve to a publisher download (datasets and supporting files
    commonly do), which is not useful evidence for a supervisor deciding if a
    submitted reference exists. Crossref search provides a stable record page;
    OpenAlex already supplies a landing page for its indexed work.
    """
    if candidate.get("source_db") == "Crossref":
        query = candidate.get("doi") or candidate.get("title")
        return f"https://search.crossref.org/?q={quote_plus(query)}" if query else None
    if candidate.get("landing_page_url"):
        return candidate["landing_page_url"]
    # Publisher indexes (IEEE, Scopus, Scholar) return no landing page; their
    # DOI resolves to the publisher's article page.
    return f"https://doi.org/{candidate['doi']}" if candidate.get("doi") else None


async def crawl_unmatched_references(connection: Connection, submission_id: str) -> int:
    """Search public metadata sources for unresolved references in one submission."""
    references = connection.execute(
        """
        SELECT dr.id, dr.title, dr.raw_text, dr.publication_year
        FROM document_references dr
        JOIN LATERAL (
          SELECT status FROM reference_verifications
          WHERE reference_id = dr.id AND source = 'crossref'
          ORDER BY created_at DESC LIMIT 1
        ) crossref ON TRUE
        -- Re-analysis appends a new parse of the same version rather than
        -- overwriting the old one, so only the latest parse is current. Reading
        -- the whole version would re-crawl every stale copy of each reference.
        WHERE dr.parsed_document_id = (
          SELECT pd.id
          FROM parsed_documents pd
          JOIN submissions s ON s.current_version_id = pd.thesis_version_id
          WHERE s.id = %s
          ORDER BY pd.created_at DESC
          LIMIT 1
        )
          AND crossref.status <> 'verified'
        ORDER BY dr.bibliography_index
        """,
        (submission_id,),
    ).fetchall()

    # A parser may surface the same bibliography entry more than once. Preserve
    # a recommendation for every stored reference (the audit trail still needs
    # each row), while querying public services only once for an identical
    # title/raw reference. This keeps a noisy draft from needlessly consuming
    # rate limits or delaying the submission flow.
    searches: dict[str, list[dict]] = {}
    recorded = 0
    for reference in references:
        query = reference["title"] or reference["raw_text"]
        cache_key = " ".join(query.lower().split())
        if cache_key not in searches:
            searches[cache_key] = await _search_public_sources(query)
        candidates = searches[cache_key]
        best = max(candidates, key=lambda item: _similarity(reference["title"], item.get("title")), default=None)
        confidence = _similarity(reference["title"], best.get("title")) if best else 0.0
        # A loose bibliographic result is evidence to inspect, not a recommendation.
        # A candidate must be substantially closer than a shared keyword. The
        # previous 0.58 threshold allowed "Completion rates and supervisory
        # load" to suggest an unrelated dataset figure merely because both
        # titles mentioned completion rates. Weak results are evidence that the
        # crawler searched, not evidence of a candidate source.
        if best is not None and confidence >= MIN_CANDIDATE_MATCH_CONFIDENCE:
            _upsert_recommendation(
                connection, submission_id, reference, best, confidence, len(candidates), best
            )
        else:
            _upsert_recommendation(
                connection, submission_id, reference, None, None, len(candidates), best
            )
        recorded += 1
    return recorded


async def _search_public_sources(query: str) -> list[dict]:
    results = await asyncio.gather(
        *(search(query, limit=RESULTS_PER_SOURCE) for search in _active_sources()),
        return_exceptions=True,
    )
    # A failing source contributes nothing; the others still count.
    return [paper for result in results if isinstance(result, list) for paper in result]


def _upsert_recommendation(
    connection: Connection,
    submission_id: str,
    reference: dict,
    candidate: dict | None,
    confidence: float | None,
    candidate_count_checked: int,
    best_candidate: dict | None,
) -> None:
    status = "candidate_found" if candidate else "no_candidate_found"
    evidence = {
        "query": reference["title"] or reference["raw_text"],
        "candidate_count_checked": candidate_count_checked,
        # Preserve why a result was rejected. Supervisors should be able to see
        # that a public search did return records without mistaking the closest
        # weak match for the student's cited work.
        "best_candidate_title": best_candidate.get("title") if best_candidate else None,
        "best_candidate_source": best_candidate.get("source_db") if best_candidate else None,
        # So a supervisor can open the rejected result and judge it themselves.
        "best_candidate_url": _public_record_url(best_candidate) if best_candidate else None,
        "best_match_confidence": _similarity(reference["title"], best_candidate.get("title"))
        if best_candidate
        else None,
    }
    if candidate and candidate.get("pdf_url"):
        copy = (candidate.get("evidence_json") or {}).get("full_text_copy") or classify_full_text_copy(
            candidate["pdf_url"]
        )
        evidence["candidate_full_text_url"] = candidate["pdf_url"]
        evidence["candidate_copy_kind"] = copy["kind"] if copy else None
        evidence["candidate_copy_label"] = copy["label"] if copy else None
    connection.execute(
        """
        INSERT INTO reference_crawl_recommendations (
          id, submission_id, reference_id, source_db, candidate_title, candidate_doi,
          candidate_authors_json, candidate_year, candidate_url, match_confidence,
          status, evidence_json
        ) VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s::jsonb)
        ON CONFLICT (reference_id) DO UPDATE SET
          source_db = EXCLUDED.source_db, candidate_title = EXCLUDED.candidate_title,
          candidate_doi = EXCLUDED.candidate_doi, candidate_authors_json = EXCLUDED.candidate_authors_json,
          candidate_year = EXCLUDED.candidate_year, candidate_url = EXCLUDED.candidate_url,
          match_confidence = EXCLUDED.match_confidence, status = EXCLUDED.status,
          evidence_json = EXCLUDED.evidence_json, updated_at = NOW()
        """,
        (
            str(uuid4()), submission_id, reference["id"], candidate.get("source_db") if candidate else None,
            candidate.get("title") if candidate else None, candidate.get("doi") if candidate else None,
            json.dumps(candidate.get("authors") or []) if candidate else "[]",
            candidate.get("year") if candidate else None,
            _public_record_url(candidate) if candidate else None,
            confidence, status, json.dumps(evidence),
        ),
    )
