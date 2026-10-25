"""Check a cited journal article against the issue it claims to be in.

A title search that finds nothing cannot tell "fabricated" from "not indexed".
A journal citation carries more than a title: journal, volume, issue, and page
range. When Crossref indexes that issue, its table of contents is direct
evidence - either the article is there, another article occupies the cited
pages, or the issue holds nothing like it.

This is evidence for a supervisor, never a verdict. Crossref coverage of a
journal is often partial (editorials only, or late deposits), so every outcome
short of a match is phrased as "not found in the indexed issue", and an issue
with no indexed research articles is reported as inconclusive, not as absence.

Only the citation's journal name, volume, and year leave the app.
"""

import logging
import re
from difflib import SequenceMatcher

import httpx

from app.core.config import settings

logger = logging.getLogger("verilearn.venue_check")

TITLE_MATCH_THRESHOLD = 0.72
# Keeps evidence_json bounded on a large issue; the supervisor needs a sample of
# what the issue does hold, not the full listing.
MAX_LISTED_ARTICLES = 15

# APA-style journal tail: "Journal Name, 43(2), 211-228." Issue is optional.
_JOURNAL_TAIL = re.compile(
    r"\.\s*(?P<journal>[^.]+?),\s*(?P<volume>\d+)\s*(?:\((?P<issue>[^)]+)\))?\s*,\s*"
    r"(?:pp?\.\s*)?(?P<first>\d+)\s*[-–—]\s*(?P<last>\d+)"
)


def parse_journal_citation(raw_text: str | None) -> dict | None:
    """Pull journal, volume, issue and page range from a reference string.

    Returns None when the reference does not look like a journal article with a
    page range - books, theses, and web pages are not checkable this way.
    """
    if not raw_text:
        return None
    matches = list(_JOURNAL_TAIL.finditer(" ".join(raw_text.split())))
    if not matches:
        return None
    match = matches[-1]
    journal = match.group("journal").strip()
    first, last = int(match.group("first")), int(match.group("last"))
    if len(journal) < 4 or last < first:
        return None
    return {
        "journal": journal,
        "volume": match.group("volume"),
        "issue": (match.group("issue") or "").strip() or None,
        "first_page": first,
        "last_page": last,
    }


def _normalize(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", value.lower().replace("&", "and")).split())


def _similarity(left: str | None, right: str | None) -> float:
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, left.lower(), right.lower()).ratio()


def _page_range(page: str | None) -> tuple[int, int] | None:
    numbers = re.findall(r"\d+", page or "")
    if not numbers:
        return None
    first = int(numbers[0])
    last = int(numbers[1]) if len(numbers) > 1 else first
    return (first, last) if last >= first else None


def _brief(article: dict) -> dict:
    return {"title": article["title"], "page": article.get("page"), "doi": article.get("doi")}


def classify_issue(citation: dict, title: str | None, articles: list[dict]) -> dict:
    """Decide what the indexed issue says about the cited article.

    Pure: takes the already-fetched volume listing, so it is testable offline.
    """
    in_issue = [
        article
        for article in articles
        if str(article.get("volume") or "") == citation["volume"]
        and (citation["issue"] is None or str(article.get("issue") or "") == citation["issue"])
    ]
    base = {
        "issue_article_count": len(in_issue),
        "issue_articles": [_brief(article) for article in in_issue[:MAX_LISTED_ARTICLES]],
    }

    best = max(in_issue, key=lambda article: _similarity(title, article["title"]), default=None)
    if best is not None and _similarity(title, best["title"]) >= TITLE_MATCH_THRESHOLD:
        return {**base, "status": "found_in_issue", "matched": _brief(best)}

    # Single-page front matter (editorials, reviewer lists) proves the issue is
    # indexed only in part; it says nothing about which research articles exist.
    research = [
        (article, pages)
        for article in in_issue
        if (pages := _page_range(article.get("page"))) and pages[1] > pages[0]
    ]
    if not research:
        return {**base, "status": "issue_not_indexed"}

    first, last = citation["first_page"], citation["last_page"]
    overlapping = [article for article, pages in research if pages[0] <= last and first <= pages[1]]
    if overlapping:
        return {
            **base,
            "status": "pages_occupied",
            "occupying_articles": [_brief(article) for article in overlapping[:5]],
        }
    return {**base, "status": "not_in_issue"}


async def check_venue(raw_text: str | None, title: str | None, year: int | None) -> dict | None:
    """Fetch the cited volume from Crossref and classify the cited issue.

    Returns None when the reference is not a checkable journal citation. Never
    raises: a failed lookup is recorded as `lookup_failed`, which the UI shows
    as "could not check", not as evidence either way.
    """
    citation = parse_journal_citation(raw_text)
    if citation is None:
        return None
    result = {**citation, "year": year}
    try:
        async with httpx.AsyncClient(
            timeout=settings.crawler_request_timeout_seconds,
            headers={"User-Agent": settings.crawler_user_agent},
        ) as client:
            journal = await _find_journal(client, citation["journal"])
            if journal is None:
                return {**result, "status": "journal_not_found"}
            result["issn"] = journal["issn"]
            articles = await _fetch_volume(client, journal["issn"], citation["volume"], year)
    except Exception as exc:  # noqa: BLE001 - one failed lookup must not stop the crawl
        logger.warning("Venue check failed for %r: %s", citation["journal"], exc)
        return {**result, "status": "lookup_failed"}
    return {**result, **classify_issue(citation, title, articles)}


def _crossref_params(**params: str) -> dict:
    if settings.crossref_mailto:
        params["mailto"] = settings.crossref_mailto
    return params


async def _find_journal(client: httpx.AsyncClient, name: str) -> dict | None:
    response = await client.get(
        f"{settings.crossref_base_url.rstrip('/')}/journals",
        params=_crossref_params(query=name, rows="5"),
    )
    response.raise_for_status()
    wanted = _normalize(name)
    for item in response.json().get("message", {}).get("items", []):
        # Exact normalized title only: a near-miss journal would compare the
        # citation against the wrong table of contents.
        if item.get("ISSN") and _normalize(item.get("title") or "") == wanted:
            return {"issn": item["ISSN"][0], "title": item["title"]}
    return None


async def _fetch_volume(
    client: httpx.AsyncClient, issn: str, volume: str, year: int | None
) -> list[dict]:
    params = _crossref_params(rows="1000", select="title,volume,issue,page,DOI")
    if year:
        # Online-first dates often precede the print issue by a year.
        params["filter"] = f"from-pub-date:{year - 1}-01-01,until-pub-date:{year + 1}-12-31"
    response = await client.get(
        f"{settings.crossref_base_url.rstrip('/')}/journals/{issn}/works", params=params
    )
    response.raise_for_status()
    return [
        {
            "title": (item.get("title") or [""])[0],
            "volume": item.get("volume"),
            "issue": item.get("issue"),
            "page": item.get("page"),
            "doi": item.get("DOI"),
        }
        for item in response.json().get("message", {}).get("items", [])
        if item.get("volume") == volume and item.get("title")
    ]
