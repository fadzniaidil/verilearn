"""External-crawl suggestions for references Crossref could not verify.

The crawler only records evidence candidates for a supervisor. It never treats a
candidate as a confirmed source and never writes into the externally owned
Second Brain vault.
"""

import asyncio
import json
from difflib import SequenceMatcher
from functools import partial
from urllib.parse import quote_plus
from uuid import uuid4

from psycopg import Connection

from app.core.config import settings
from app.services.references.crawler_sources import (
    ArxivCrawlerService,
    CrawlerCrossrefService,
    DoiRegistryService,
    GoogleScholarCrawlerService,
    IEEECrawlerService,
    OpenAlexCrawlerService,
    ScopusCrawlerService,
    SemanticScholarCrawlerService,
    SpringerCrawlerService,
    classify_full_text_copy,
    prefer_full_text_pdf,
)
from app.services.references.venue_check import check_venue

MIN_CANDIDATE_MATCH_CONFIDENCE = 0.72
RESULTS_PER_SOURCE = 3


def _active_sources() -> list:
    """Keyless sources always; keyed publisher indexes only once configured.

    An unconfigured keyed source would return nothing anyway, but leaving it
    out keeps `candidate_count_checked` honest about what was actually asked.
    """
    sources = [
        CrawlerCrossrefService.search_citation,
        # Existence, not download: a paywalled article is still a real one.
        partial(OpenAlexCrawlerService.search, open_access_only=False),
        ArxivCrawlerService.search,
        SemanticScholarCrawlerService.search,
    ]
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


def _surname(text: str | None) -> str | None:
    """First author's surname from an APA-style author list or a display name."""
    if not text:
        return None
    first = text.split(",")[0] if "," in text else text.split()[-1]
    letters = "".join(ch for ch in first.lower() if ch.isalpha())
    return letters or None


def identity_check(reference: dict, candidate: dict) -> dict:
    """Whether the candidate's year and first author agree with the citation.

    None means "cannot tell" (a field is missing on either side), which never
    disqualifies; only a positive contradiction does.
    """
    cited_year, found_year = reference.get("publication_year"), candidate.get("year")
    year_match = None if not cited_year or not found_year else abs(int(cited_year) - int(found_year)) <= 1
    cited_author = _surname(reference.get("authors_text"))
    found_authors = [_surname(name) for name in candidate.get("authors") or []]
    found_authors = [name for name in found_authors if name]
    author_match = None if not cited_author or not found_authors else cited_author in found_authors
    return {"year_match": year_match, "author_match": author_match}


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
        SELECT dr.id, dr.title, dr.raw_text, dr.publication_year, dr.authors_text, dr.doi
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
        # The issue's table of contents can show a citation is not where it
        # claims to be, which a title search that found nothing cannot.
        venue = await check_venue(reference["raw_text"], reference["title"], reference["publication_year"])
        best = max(candidates, key=lambda item: _similarity(reference["title"], item.get("title")), default=None)
        # Among title matches, take the best one whose year and first author do
        # not contradict the citation. A famous title is re-posted, summarised
        # and answered by other papers ("Is Attention All You Need?"); a 2025
        # repost of a 2017 paper must not become the cited work.
        eligible = [
            item for item in candidates
            if _similarity(reference["title"], item.get("title")) >= MIN_CANDIDATE_MATCH_CONFIDENCE
            and False not in identity_check(reference, item).values()
        ]
        if eligible:
            best = max(eligible, key=lambda item: _similarity(reference["title"], item.get("title")))
        confidence = _similarity(reference["title"], best.get("title")) if best else 0.0
        # A loose bibliographic result is evidence to inspect, not a recommendation.
        # A candidate must be substantially closer than a shared keyword. The
        # previous 0.58 threshold allowed "Completion rates and supervisory
        # load" to suggest an unrelated dataset figure merely because both
        # titles mentioned completion rates. Weak results are evidence that the
        # crawler searched, not evidence of a candidate source.
        candidate = best if eligible else None
        # The student's own DOI outranks any title search: it names one record.
        # It still has to agree with the citation, because a DOI pointing at a
        # different paper is itself a fabrication signal, not a match.
        doi_resolution = await _resolve_cited_doi(reference)
        if doi_resolution and doi_resolution["status"] == "resolved" and doi_resolution["agrees"]:
            candidate = doi_resolution.pop("paper")
            confidence = _similarity(reference["title"], candidate["title"])
        elif doi_resolution:
            doi_resolution.pop("paper", None)
        if candidate is None and venue and venue.get("status") == "found_in_issue" and venue["matched"].get("doi"):
            # The title search missed it, but the cited issue lists it: that
            # table-of-contents entry is as strong a candidate as a title hit.
            matched = venue["matched"]
            candidate = {
                "source_db": "Crossref",
                "title": matched["title"],
                "doi": matched["doi"],
                "year": reference["publication_year"],
                "pdf_url": f"https://doi.org/{matched['doi']}",
            }
            confidence = _similarity(reference["title"], matched["title"])
        if candidate is not None:
            # Find a lawful full-text copy (publisher OA, Unpaywall, CORE) so a
            # supervisor can stage it for the Second Brain. None is a normal
            # outcome for a paywalled article.
            candidate = await prefer_full_text_pdf(candidate)
            _upsert_recommendation(
                connection, submission_id, reference, candidate, confidence, len(candidates), best, venue,
                doi_resolution,
            )
        else:
            _upsert_recommendation(
                connection, submission_id, reference, None, None, len(candidates), best, venue,
                doi_resolution,
            )
        recorded += 1
    return recorded


async def _resolve_cited_doi(reference: dict) -> dict | None:
    """Resolve the DOI the student cited, and say whether it is this work.

    Statuses: `resolved` (with `agrees`), `not_registered` (doi.org has no such
    DOI anywhere), `lookup_failed`. None when the reference carries no DOI.
    """
    if not reference.get("doi"):
        return None
    result = await DoiRegistryService.resolve(reference["doi"])
    if result["status"] != "resolved":
        return result
    paper = result["paper"]
    title_similarity = _similarity(reference["title"], paper["title"])
    identity = identity_check(reference, paper)
    return {
        **result,
        "registered_title": paper["title"],
        "registered_year": paper["year"],
        "title_similarity": round(title_similarity, 3),
        **identity,
        "agrees": title_similarity >= MIN_CANDIDATE_MATCH_CONFIDENCE and False not in identity.values(),
    }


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
    venue_check: dict | None = None,
    doi_resolution: dict | None = None,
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
        # Why a close title was still rejected: shown so a supervisor sees a
        # 2025 repost of a 2017 paper as exactly that.
        "best_candidate_year": best_candidate.get("year") if best_candidate else None,
        "best_candidate_identity": identity_check(reference, best_candidate) if best_candidate else None,
        "venue_check": venue_check,
        "doi_resolution": doi_resolution,
        "candidate_oa_status": candidate.get("oa_status") if candidate else None,
        "candidate_license": candidate.get("license") if candidate else None,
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
