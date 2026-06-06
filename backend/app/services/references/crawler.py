from dataclasses import dataclass

from app.services.references.crossref import (
    CrossrefLookup,
    CrossrefWork,
    author_overlap,
    normalize_doi,
    title_similarity,
)

PLANNED_SOURCES = (
    "crossref",
    "scopus",
    "ieee_xplore",
    "acm_digital_library",
    "google_scholar",
)

MVP_DISABLED_SOURCES = tuple(source for source in PLANNED_SOURCES if source != "crossref")


@dataclass(frozen=True)
class SourceCrawlResult:
    source: str
    enabled: bool
    lookup_key: str | None
    request_url: str | None
    status_code: int | None
    existence_status: str
    indexed: bool
    error_message: str | None
    matched_metadata: dict
    notes: list[str]


@dataclass(frozen=True)
class ReferenceCrawlResult:
    source: str
    lookup: CrossrefLookup
    status: str
    confidence: float
    explanation: str
    uncertainty_flags: list[str]
    match_features: dict
    indexed_sources: list[str]
    source_results: list[SourceCrawlResult]

    @property
    def evidence_json(self) -> dict:
        return {
            "module": "ai_reference_crawler",
            "target_sources": list(PLANNED_SOURCES),
            "searched_sources": [result.source for result in self.source_results if result.enabled],
            "disabled_sources": [
                {
                    "source": result.source,
                    "reason": result.notes[0] if result.notes else "disabled",
                }
                for result in self.source_results
                if not result.enabled
            ],
            "indexed_sources": self.indexed_sources,
            "match_features": self.match_features,
            "source_results": [
                {
                    "source": result.source,
                    "enabled": result.enabled,
                    "lookup_key": result.lookup_key,
                    "request_url": result.request_url,
                    "status_code": result.status_code,
                    "existence_status": result.existence_status,
                    "indexed": result.indexed,
                    "error_message": result.error_message,
                    "matched_metadata": result.matched_metadata,
                    "notes": result.notes,
                }
                for result in self.source_results
            ],
        }


class AIReferenceCrawler:
    """MVP reference crawler using Crossref with explicit planned-source evidence."""

    def crawl(self, reference: dict, lookup: CrossrefLookup) -> ReferenceCrawlResult:
        status, confidence, explanation, flags, match_features = self._assess_match(reference, lookup)
        indexed_sources = ["crossref"] if lookup.work else []
        source_results = [
            _crossref_source_result(lookup),
            *[
                SourceCrawlResult(
                    source=source,
                    enabled=False,
                    lookup_key=None,
                    request_url=None,
                    status_code=None,
                    existence_status="not_checked",
                    indexed=False,
                    error_message=None,
                    matched_metadata={},
                    notes=["not_configured_for_mvp"],
                )
                for source in MVP_DISABLED_SOURCES
            ],
        ]
        return ReferenceCrawlResult(
            source="crossref",
            lookup=lookup,
            status=status,
            confidence=confidence,
            explanation=explanation,
            uncertainty_flags=flags,
            match_features=match_features,
            indexed_sources=indexed_sources,
            source_results=source_results,
        )

    def _assess_match(
        self,
        reference: dict,
        lookup: CrossrefLookup,
    ) -> tuple[str, float, str, list[str], dict]:
        flags: list[str] = []
        if lookup.error_message:
            return (
                "lookup_failed",
                0.0,
                lookup.error_message,
                ["crossref_lookup_failed"],
                _empty_match_features(reference, lookup.work),
            )
        if lookup.work is None:
            return (
                "not_found",
                0.0,
                "No Crossref work matched this reference.",
                ["crossref_not_found"],
                _empty_match_features(reference, None),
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
            return (
                "conflict",
                confidence,
                "Crossref metadata conflicts with extracted reference metadata.",
                flags,
                match_features,
            )
        if confidence >= 0.82:
            return (
                "verified",
                confidence,
                "Crossref metadata strongly matches the extracted reference.",
                flags,
                match_features,
            )
        if confidence >= 0.45:
            flags.append("low_match_confidence")
            return (
                "uncertain",
                confidence,
                "Crossref returned a possible match, but confidence is not high enough for automatic approval.",
                flags,
                match_features,
            )

        flags.append("weak_crossref_match")
        return (
            "uncertain",
            confidence,
            "Crossref returned metadata, but the extracted reference only weakly matches it.",
            flags,
            match_features,
        )


def _crossref_source_result(lookup: CrossrefLookup) -> SourceCrawlResult:
    if lookup.error_message:
        existence_status = "lookup_failed"
    elif lookup.work is None:
        existence_status = "not_found"
    else:
        existence_status = "found"
    return SourceCrawlResult(
        source="crossref",
        enabled=True,
        lookup_key=lookup.lookup_key,
        request_url=lookup.request_url,
        status_code=lookup.status_code,
        existence_status=existence_status,
        indexed=lookup.work is not None,
        error_message=lookup.error_message,
        matched_metadata=_work_metadata(lookup.work),
        notes=[],
    )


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
