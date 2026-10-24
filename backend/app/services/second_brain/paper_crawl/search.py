"""Run planned queries against the keyless scholarly APIs and build one candidate list.

Reuses the reference crawler's source clients; this module only adds topic-level
fan-out, de-duplication, and the open-access lookup. It finds where a legal
full-text copy lives but downloads nothing.
"""

import asyncio
import re
from functools import partial

from app.services.references.crawler_sources import (
    ArxivCrawlerService,
    OpenAlexCrawlerService,
    SemanticScholarCrawlerService,
    classify_full_text_copy,
    prefer_full_text_pdf,
)
from app.services.references.crossref import normalize_doi

RESULTS_PER_SOURCE = 10
MAX_CANDIDATES = 60
# Unpaywall and CORE are polite-use APIs; a shortlist is not worth a ban.
OA_LOOKUP_CONCURRENCY = 4


def _sources() -> list:
    # Keyless, metadata-rich sources only. Google Scholar is deliberately
    # absent: its terms do not allow automated searching.
    return [
        partial(OpenAlexCrawlerService.search, open_access_only=False),
        SemanticScholarCrawlerService.search,
        ArxivCrawlerService.search,
    ]


def drop_excluded(candidates: list[dict], terms: list[str]) -> tuple[list[dict], int]:
    """Remove candidates whose title contains an exclude term, as a whole word."""
    if not terms:
        return candidates, 0
    pattern = re.compile(r"\b(" + "|".join(re.escape(term.lower()) for term in terms) + r")\b")
    kept = [paper for paper in candidates if not pattern.search((paper.get("title") or "").lower())]
    return kept, len(candidates) - len(kept)


def dedupe_key(paper: dict) -> str | None:
    doi = (paper.get("doi") or "").strip()
    if doi:
        return f"doi:{normalize_doi(doi)}"
    title = re.sub(r"[^a-z0-9]+", " ", (paper.get("title") or "").lower()).strip()
    return f"title:{title}" if len(title) >= 10 else None


def merge_candidates(result_lists: list[list[dict]], *, year_from: int | None, year_to: int | None) -> list[dict]:
    """Interleave sources so the cap keeps variety, then drop duplicates and out-of-range years.

    The first copy of a paper wins, but a later copy fills fields it lacked
    (an abstract from Semantic Scholar for an OpenAlex hit, say).
    """
    merged: dict[str, dict] = {}
    longest = max((len(papers) for papers in result_lists), default=0)
    for position in range(longest):
        for papers in result_lists:
            if position >= len(papers):
                continue
            paper = papers[position]
            key = dedupe_key(paper)
            if key is None:
                continue
            year = paper.get("year")
            if isinstance(year, int) and (
                (year_from is not None and year < year_from) or (year_to is not None and year > year_to)
            ):
                continue
            if key in merged:
                existing = merged[key]
                for field in ("abstract", "doi", "journal_conference", "year", "pdf_url"):
                    if not existing.get(field) and paper.get(field):
                        existing[field] = paper[field]
                continue
            merged[key] = {**paper, "dedupe_key": key}
    return list(merged.values())[:MAX_CANDIDATES]


async def search_topic(queries: list[str], *, year_from: int | None, year_to: int | None) -> list[dict]:
    calls = [search(query, limit=RESULTS_PER_SOURCE) for query in queries for search in _sources()]
    results = await asyncio.gather(*calls, return_exceptions=True)
    # A failing source contributes nothing; the others still count.
    lists = [result for result in results if isinstance(result, list)]
    candidates = merge_candidates(lists, year_from=year_from, year_to=year_to)
    semaphore = asyncio.Semaphore(OA_LOOKUP_CONCURRENCY)

    async def resolve(paper: dict) -> dict:
        async with semaphore:
            try:
                return await prefer_full_text_pdf(paper)
            except Exception:  # noqa: BLE001 - an OA lookup failure only means "no copy known"
                return paper

    resolved = await asyncio.gather(*(resolve(paper) for paper in candidates))
    return [to_candidate_row(paper) for paper in resolved]


def to_candidate_row(paper: dict) -> dict:
    pdf_url = paper.get("pdf_url") or None
    # A bare DOI link is the publisher's landing page, not a fetchable copy.
    if pdf_url and pdf_url.startswith("https://doi.org/"):
        pdf_url = None
    copy = classify_full_text_copy(pdf_url)
    doi = (paper.get("doi") or "").strip()
    return {
        "dedupe_key": paper["dedupe_key"],
        "doi": normalize_doi(doi) if doi else None,
        "title": " ".join((paper.get("title") or "").split())[:1000],
        "authors": [author for author in paper.get("authors") or [] if author][:30],
        "year": paper.get("year") if isinstance(paper.get("year"), int) else None,
        "venue": paper.get("journal_conference"),
        "abstract": paper.get("abstract"),
        "source_db": paper.get("source_db"),
        "landing_page_url": paper.get("landing_page_url"),
        "oa_pdf_url": pdf_url,
        "license": paper.get("license"),
        "oa_status": paper.get("oa_status"),
        "copy_kind": copy["kind"] if copy else None,
        "copy_label": copy["label"] if copy else None,
    }
