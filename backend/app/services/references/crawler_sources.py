import asyncio
import logging
import re
import time
from html.parser import HTMLParser
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode, urljoin, urlparse
from xml.etree import ElementTree

import httpx

from app.core.config import settings
from app.services.references.crossref import normalize_doi

logger = logging.getLogger("verilearn.reference_crawler")


class CrawlerCrossrefService:
    @classmethod
    async def resolve_doi(cls, doi: str) -> dict:
        cleaned = normalize_doi(doi)
        url = f"{settings.crossref_base_url.rstrip('/')}/works/{cleaned}"
        headers = {"User-Agent": settings.crawler_user_agent}

        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, headers=headers)
            if response.status_code == 404:
                return {"status": "invalid", "source_db": "Crossref", "message": "DOI not found in Crossref registry"}
            if response.status_code != 200:
                return {
                    "status": "error",
                    "source_db": "Crossref",
                    "message": f"Crossref server responded with status: {response.status_code}",
                }

            work = response.json().get("message", {})
            authors = [
                f"{author.get('given', '')} {author.get('family', '')}".strip()
                for author in work.get("author", [])
                if isinstance(author, dict)
            ]
            links = work.get("link", [])
            pdf_url = _first_pdf_url(links) or (f"https://doi.org/{work['DOI']}" if work.get("DOI") else None)
            abstract = _strip_crossref_abstract(work.get("abstract", ""))

            return {
                "status": "valid",
                "doi": cleaned,
                "title": _first(work.get("title")),
                "authors": authors,
                "journal": _first(work.get("container-title")),
                "year": _publication_year(work),
                "publisher": work.get("publisher"),
                "abstract": abstract,
                "pdf_url": pdf_url,
                "source_db": "Crossref",
            }
        except Exception as exc:
            logger.error("Crossref DOI crawler failed for %s: %s", cleaned, exc)
            return {"status": "error", "source_db": "Crossref", "message": f"Crossref service error: {exc}"}

    @classmethod
    async def search_citation(cls, query: str, limit: int = 5) -> list[dict]:
        url = f"{settings.crossref_base_url.rstrip('/')}/works"
        params = {"query": query, "rows": str(limit)}
        if settings.crossref_mailto:
            params["mailto"] = settings.crossref_mailto
        headers = {"User-Agent": settings.crawler_user_agent}

        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, params=params, headers=headers)
            if response.status_code != 200:
                logger.warning("Crossref crawler search returned HTTP %s", response.status_code)
                return []

            items = response.json().get("message", {}).get("items", [])
            return [_paper_from_crossref_item(item) for item in items[:limit] if isinstance(item, dict)]
        except Exception as exc:
            logger.error("Crossref crawler search failed for %r: %s", query, exc)
            return []


class ArxivCrawlerService:
    # arXiv's API terms ask for one request every three seconds. Bursts are
    # refused with HTTP 406 rather than 429, which reads like a bad request but
    # is throttling: back-to-back submission crawls hit it on every call.
    MIN_INTERVAL_SECONDS = 3.0
    _locks: dict[int, asyncio.Lock] = {}
    _last_request_at = 0.0

    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        # One lock per event loop: the submission crawl runs under its own
        # asyncio.run(), and a Lock cannot be shared across loops.
        lock = cls._locks.setdefault(id(asyncio.get_running_loop()), asyncio.Lock())
        async with lock:
            wait = cls._last_request_at + cls.MIN_INTERVAL_SECONDS - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                return await cls._search(query, limit)
            finally:
                cls._last_request_at = time.monotonic()

    @classmethod
    async def _search(cls, query: str, limit: int) -> list[dict]:
        params = {
            "search_query": f"all:{query}",
            "start": "0",
            "max_results": str(limit),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        url = f"{settings.arxiv_base_url}?{urlencode(params)}"
        try:
            status, body = await asyncio.to_thread(_fetch_arxiv, url)
            if status != 200:
                logger.warning("arXiv crawler search returned HTTP %s", status)
                return []
            return _papers_from_arxiv_feed(body, limit)
        except Exception as exc:
            logger.error("arXiv crawler search failed for %r: %s", query, exc)
            return []


def _fetch_arxiv(url: str) -> tuple[int, str]:
    """Fetch from arXiv with the standard library, not httpx.

    arXiv's front end answers every httpx request with an empty HTTP 406 while
    urllib, http.client and curl get 200 for the same URL and headers (checked
    2026-09-25; the difference sits below the request bytes, which are
    identical). The export API is unauthenticated, so there is nothing httpx
    offers here that urllib does not.
    """
    request = urllib.request.Request(url, headers={"User-Agent": settings.crawler_user_agent})
    try:
        with urllib.request.urlopen(request, timeout=settings.crawler_request_timeout_seconds) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, ""

class OpenAlexCrawlerService:
    @classmethod
    async def resolve_doi(cls, doi: str) -> dict:
        cleaned = normalize_doi(doi)
        url = f"{settings.openalex_base_url.rstrip('/')}/works/doi:{quote(cleaned, safe='')}"
        params = _openalex_params()
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, params=params, headers={"User-Agent": settings.crawler_user_agent})
            if response.status_code == 404:
                return {"status": "invalid", "source_db": "OpenAlex", "message": "DOI not found in OpenAlex"}
            if response.status_code != 200:
                return {"status": "error", "source_db": "OpenAlex", "message": f"OpenAlex server responded with status: {response.status_code}"}
            return _doi_result_from_openalex_work(response.json())
        except Exception as exc:
            logger.error("OpenAlex DOI crawler failed for %s: %s", cleaned, exc)
            return {"status": "error", "source_db": "OpenAlex", "message": f"OpenAlex service error: {exc}"}

    @classmethod
    async def search(cls, query: str, limit: int = 5, open_access_only: bool = True) -> list[dict]:
        """Search OpenAlex works.

        `open_access_only` suits the download crawler, which needs a fetchable
        copy. Checking whether a cited work exists must pass False: a paywalled
        article is still a real one.
        """
        url = f"{settings.openalex_base_url.rstrip('/')}/works"
        params = {
            **_openalex_params(),
            "search": query,
            "per-page": str(limit),
        }
        if open_access_only:
            params["filter"] = "is_oa:true"
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, params=params, headers={"User-Agent": settings.crawler_user_agent})
            if response.status_code != 200:
                logger.warning("OpenAlex crawler search returned HTTP %s", response.status_code)
                return []
            results = response.json().get("results", [])
            return [_paper_from_openalex_work(work) for work in results[:limit] if isinstance(work, dict)]
        except Exception as exc:
            logger.error("OpenAlex crawler search failed for %r: %s", query, exc)
            return []


class SemanticScholarCrawlerService:
    """Keyless metadata search with broad coverage of paywalled and grey literature."""

    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        url = f"{settings.semantic_scholar_base_url.rstrip('/')}/paper/search"
        params = {
            "query": query,
            "limit": str(limit),
            "fields": "title,abstract,authors,year,venue,externalIds,url,openAccessPdf",
        }
        headers = {"User-Agent": settings.crawler_user_agent}
        if settings.semantic_scholar_api_key:
            headers["x-api-key"] = settings.semantic_scholar_api_key
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, params=params, headers=headers)
            if response.status_code != 200:
                # 429 is routine on the shared keyless pool; the other sources still count.
                logger.warning("Semantic Scholar search returned HTTP %s", response.status_code)
                return []
            results = response.json().get("data") or []
            return [_paper_from_semantic_scholar(paper) for paper in results[:limit] if isinstance(paper, dict)]
        except Exception as exc:
            logger.error("Semantic Scholar search failed for %r: %s", query, exc)
            return []


def _paper_from_semantic_scholar(paper: dict) -> dict:
    external = paper.get("externalIds") or {}
    pdf = paper.get("openAccessPdf") or {}
    return {
        "source_db": "Semantic Scholar",
        "doi": external.get("DOI") or "",
        "title": paper.get("title") or "",
        "authors": [author.get("name", "") for author in paper.get("authors") or [] if author.get("name")],
        "journal_conference": paper.get("venue") or None,
        "year": paper.get("year"),
        "abstract": paper.get("abstract") or None,
        "pdf_url": pdf.get("url") or None,
        "quartile_index": None,
        "landing_page_url": paper.get("url"),
        "evidence_json": {"source": "semantic_scholar", "paper_id": paper.get("paperId")},
    }


class DoiRegistryService:
    """Resolve a DOI through doi.org, whichever agency registered it.

    Crossref verification only sees Crossref DOIs. arXiv, Zenodo and many
    datasets are DataCite DOIs, so a genuine citation like
    10.48550/arXiv.1706.03762 looks "unverified" to it. doi.org content
    negotiation answers for every registration agency in one format (CSL JSON),
    and a 404 there means the DOI is registered nowhere.
    """

    @classmethod
    async def resolve(cls, doi: str) -> dict:
        cleaned = normalize_doi(doi)
        try:
            async with httpx.AsyncClient(
                timeout=settings.crawler_request_timeout_seconds, follow_redirects=True
            ) as client:
                response = await client.get(
                    f"https://doi.org/{quote(cleaned, safe='/')}",
                    headers={
                        "Accept": "application/vnd.citationstyles.csl+json",
                        "User-Agent": settings.crawler_user_agent,
                    },
                )
            if response.status_code == 404:
                return {"status": "not_registered", "doi": cleaned}
            if response.status_code != 200:
                return {"status": "lookup_failed", "doi": cleaned, "message": f"HTTP {response.status_code}"}
            return {"status": "resolved", "doi": cleaned, "paper": _paper_from_csl(response.json(), cleaned)}
        except Exception as exc:
            logger.warning("doi.org resolution failed for %s: %s", cleaned, exc)
            return {"status": "lookup_failed", "doi": cleaned, "message": type(exc).__name__}


def _paper_from_csl(csl: dict, doi: str) -> dict:
    issued = ((csl.get("issued") or {}).get("date-parts") or [[None]])[0]
    title = csl.get("title")
    container = csl.get("container-title")
    return {
        "source_db": "DOI registry",
        "doi": doi,
        "title": (title[0] if isinstance(title, list) else title) or "",
        "authors": [
            f"{author.get('given', '')} {author.get('family', '')}".strip()
            for author in csl.get("author") or []
            if isinstance(author, dict) and author.get("family")
        ],
        "journal_conference": (container[0] if isinstance(container, list) and container else container) or None,
        "year": issued[0] if issued and isinstance(issued[0], int) else None,
        # The registered landing URL; prefer_full_text_pdf turns arXiv abs pages
        # into their PDF and leaves publisher pages to Unpaywall.
        "pdf_url": csl.get("URL"),
        "landing_page_url": csl.get("URL"),
        "evidence_json": {"source": "doi_registry", "registry_type": csl.get("type"), "publisher": csl.get("publisher")},
    }


class CoreService:
    """Repository copies (often author manuscripts) of a DOI, via CORE.

    Only used once `CORE_API_KEY` is set; without it CORE answers 401, and an
    unconfigured source should cost nothing.
    """

    @classmethod
    async def find_pdf_by_doi(cls, doi: str) -> dict | None:
        if not settings.core_api_key:
            return None
        cleaned = normalize_doi(doi)
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(
                    f"{settings.core_base_url.rstrip('/')}/search/works",
                    params={"q": f'doi:"{cleaned}"', "limit": "3"},
                    headers={
                        "Authorization": f"Bearer {settings.core_api_key}",
                        "User-Agent": settings.crawler_user_agent,
                    },
                )
            if response.status_code != 200:
                logger.warning("CORE search returned HTTP %s", response.status_code)
                return None
            for work in response.json().get("results") or []:
                if normalize_doi(work.get("doi") or "") == cleaned and work.get("downloadUrl"):
                    return {
                        "pdf_url": work["downloadUrl"],
                        "landing_page_url": (work.get("links") or [{}])[0].get("url"),
                        "core_id": work.get("id"),
                    }
        except Exception as exc:
            logger.error("CORE lookup failed for %s: %s", cleaned, exc)
        return None


class UnpaywallService:
    @classmethod
    async def resolve_doi(cls, doi: str) -> dict:
        cleaned = normalize_doi(doi)
        url = f"https://api.unpaywall.org/v2/{quote(cleaned, safe='')}?email={quote(settings.unpaywall_email)}"
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, headers={"User-Agent": settings.crawler_user_agent})
            if response.status_code == 404:
                return {"status": "invalid", "source_db": "Unpaywall", "message": "DOI not found in Unpaywall"}
            if response.status_code != 200:
                return {"status": "error", "source_db": "Unpaywall", "message": f"Unpaywall server responded with status: {response.status_code}"}
            return _doi_result_from_unpaywall(response.json())
        except Exception as exc:
            logger.error("Unpaywall DOI lookup failed for %s: %s", cleaned, exc)
            return {"status": "error", "source_db": "Unpaywall", "message": f"Unpaywall service error: {exc}"}


async def prefer_full_text_pdf(paper: dict) -> dict:
    enriched = {**paper}
    current_url = enriched.get("pdf_url") or ""
    if _looks_like_full_text_pdf(current_url):
        return enriched

    if "arxiv.org/abs/" in current_url:
        enriched["landing_page_url"] = enriched.get("landing_page_url") or current_url
        enriched["pdf_url"] = arxiv_abs_to_pdf_url(current_url)
        enriched["oa_status"] = enriched.get("oa_status") or "gold"
        enriched["evidence_json"] = {
            **(enriched.get("evidence_json") or {}),
            "full_text_resolution": {"source": "arxiv", "status": "resolved_abs_to_pdf"},
        }
        return enriched

    doi = enriched.get("doi")
    if doi:
        unpaywall = await UnpaywallService.resolve_doi(doi)
        if unpaywall.get("status") == "valid":
            enriched["oa_status"] = unpaywall.get("oa_status") or enriched.get("oa_status")
            enriched["license"] = unpaywall.get("license") or enriched.get("license")
            enriched["landing_page_url"] = unpaywall.get("landing_page_url") or enriched.get("landing_page_url")
            enriched["evidence_json"] = {
                **(enriched.get("evidence_json") or {}),
                "full_text_resolution": {
                    "source": "unpaywall",
                    "is_oa": unpaywall.get("evidence_json", {}).get("is_oa"),
                    "host_type": unpaywall.get("evidence_json", {}).get("host_type"),
                },
            }
            if unpaywall.get("pdf_url"):
                enriched["pdf_url"] = unpaywall["pdf_url"]
                return enriched

            # Unpaywall can confirm a work is open access without knowing its PDF
            # URL. The publisher's landing page usually states it; reading it is
            # only done for a confirmed-OA work, so it never reaches for a paywall.
            if unpaywall.get("evidence_json", {}).get("is_oa"):
                landing = unpaywall.get("landing_page_url") or f"https://doi.org/{normalize_doi(doi)}"
                discovered = await citation_pdf_url(landing)
                if discovered:
                    enriched["pdf_url"] = discovered
                    enriched["evidence_json"]["full_text_resolution"]["pdf_from"] = "publisher_citation_pdf_url"
                    return enriched

        core = await CoreService.find_pdf_by_doi(doi)
        if core:
            enriched["pdf_url"] = core["pdf_url"]
            enriched["landing_page_url"] = enriched.get("landing_page_url") or core.get("landing_page_url")
            enriched["evidence_json"] = {
                **(enriched.get("evidence_json") or {}),
                "full_text_resolution": {"source": "core", "core_id": core.get("core_id")},
            }
            return enriched

    if current_url.startswith("https://doi.org/"):
        enriched["landing_page_url"] = enriched.get("landing_page_url") or current_url
        enriched["pdf_url"] = None
        enriched["evidence_json"] = {
            **(enriched.get("evidence_json") or {}),
            "full_text_resolution": {"status": "no_open_access_pdf_found"},
        }
    return enriched


async def citation_pdf_url(landing_url: str) -> str | None:
    """The PDF URL a publisher's landing page declares in `citation_pdf_url`."""
    try:
        async with httpx.AsyncClient(
            timeout=settings.crawler_request_timeout_seconds, follow_redirects=True
        ) as client:
            response = await client.get(
                landing_url,
                headers={"User-Agent": settings.crawler_user_agent, "Accept": "text/html"},
            )
        if response.status_code != 200 or "html" not in response.headers.get("Content-Type", ""):
            return None
        parser = PdfLinkParser(str(response.url))
        parser.feed(response.text)
        return urljoin(str(response.url), parser.citation_pdf_url) if parser.citation_pdf_url else None
    except Exception as exc:
        logger.warning("citation_pdf_url lookup failed for %s: %s", landing_url, exc)
        return None


def has_full_text_pdf(paper: dict) -> bool:
    return _looks_like_full_text_pdf(paper.get("pdf_url") or "")


class ScopusCrawlerService:
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if not settings.scopus_api_key:
            logger.info("Scopus crawler disabled because SCOPUS_API_KEY is not configured")
            return []

        url = "https://api.elsevier.com/content/search/scopus"
        headers = {
            "X-ELS-APIKey": settings.scopus_api_key,
            "Accept": "application/json",
            "User-Agent": settings.crawler_user_agent,
        }
        params = {"query": f"TITLE-ABS-KEY({query})", "count": str(limit)}
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, headers=headers, params=params)
            if response.status_code != 200:
                logger.warning("Scopus crawler returned HTTP %s", response.status_code)
                return []

            papers = []
            for entry in response.json().get("search-results", {}).get("entry", [])[:limit]:
                doi = entry.get("prism:doi") or ""
                citations = int(entry.get("citedby-count") or 0)
                papers.append(
                    {
                        "source_db": "Scopus",
                        "doi": doi,
                        "title": entry.get("dc:title", ""),
                        "authors": [entry["dc:creator"]] if entry.get("dc:creator") else [],
                        "journal_conference": entry.get("prism:publicationName", "Scopus Journal"),
                        "year": _year_from_date(entry.get("prism:coverDate")),
                        "pdf_url": f"https://doi.org/{doi}" if doi else None,
                        "quartile_index": "Q1" if citations > 50 else ("Q2" if citations > 20 else "Q3"),
                    }
                )
            return papers
        except Exception as exc:
            logger.error("Scopus crawler failed for %r: %s", query, exc)
            return []


class IEEECrawlerService:
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if not settings.ieee_xplore_api_key:
            logger.info("IEEE Xplore crawler disabled because IEEE_XPLORE_API_KEY is not configured")
            return []

        url = "https://ieeexploreapi.ieee.org/api/v1/search/articles"
        params = {
            "apikey": settings.ieee_xplore_api_key,
            "title": query,
            "max_records": str(limit),
            "format": "json",
        }
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, params=params, headers={"User-Agent": settings.crawler_user_agent})
            if response.status_code != 200:
                logger.warning("IEEE Xplore crawler returned HTTP %s", response.status_code)
                return []

            papers = []
            for article in response.json().get("articles", [])[:limit]:
                authors = [
                    author.get("full_name", "")
                    for author in article.get("authors", {}).get("authors", [])
                    if author.get("full_name")
                ]
                doi = article.get("doi") or ""
                papers.append(
                    {
                        "source_db": "IEEE Xplorer",
                        "doi": doi,
                        "title": article.get("title", ""),
                        "authors": authors,
                        "journal_conference": article.get("publication_title", "IEEE Publication"),
                        "year": int(article.get("publication_year") or 2024),
                        "pdf_url": article.get("pdf_url") or (f"https://doi.org/{doi}" if doi else None),
                        "quartile_index": "Q1",
                    }
                )
            return papers
        except Exception as exc:
            logger.error("IEEE crawler failed for %r: %s", query, exc)
            return []


class SpringerCrawlerService:
    """Springer Nature Meta API: metadata for Springer, Nature and BMC works."""

    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if not settings.springer_api_key:
            logger.info("Springer Nature crawler disabled because SPRINGER_API_KEY is not configured")
            return []

        params = {"q": f'title:"{query}"', "p": str(limit), "api_key": settings.springer_api_key}
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(
                    "https://api.springernature.com/meta/v2/json",
                    params=params,
                    headers={"User-Agent": settings.crawler_user_agent},
                )
            if response.status_code != 200:
                logger.warning("Springer Nature crawler returned HTTP %s", response.status_code)
                return []
            return [_paper_from_springer_record(record) for record in response.json().get("records", [])[:limit]]
        except Exception as exc:
            logger.error("Springer Nature crawler failed for %r: %s", query, exc)
            return []


def _paper_from_springer_record(record: dict) -> dict:
    doi = record.get("doi") or ""
    urls = record.get("url") or []
    pdf_url = next((u.get("value") for u in urls if u.get("format") == "pdf"), None)
    landing = next((u.get("value") for u in urls if u.get("format") == "html"), None)
    year = (record.get("publicationDate") or "")[:4]
    return {
        "source_db": "Springer Nature",
        "doi": doi,
        "title": record.get("title", ""),
        "authors": [c.get("creator", "") for c in record.get("creators", []) if c.get("creator")],
        "journal_conference": record.get("publicationName"),
        "year": int(year) if year.isdigit() else None,
        # Only an explicit PDF link is a full-text candidate; open access is not implied.
        "pdf_url": pdf_url if record.get("openaccess") == "true" else None,
        "oa_status": "open" if record.get("openaccess") == "true" else None,
        "landing_page_url": landing or (f"https://doi.org/{doi}" if doi else None),
    }


class GoogleScholarCrawlerService:
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if settings.serpapi_api_key:
            return await cls._query_serpapi(query, limit)
        logger.info("Google Scholar crawler disabled because SERPAPI_API_KEY is not configured")
        return []

    @classmethod
    async def _query_serpapi(cls, query: str, limit: int) -> list[dict]:
        params = {
            "engine": "google_scholar",
            "q": query,
            "api_key": settings.serpapi_api_key,
            "num": str(limit),
        }
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get("https://serpapi.com/search", params=params)
            if response.status_code != 200:
                logger.warning("Google Scholar SerpAPI crawler returned HTTP %s", response.status_code)
                return []

            papers = []
            for paper in response.json().get("organic_results", [])[:limit]:
                info = paper.get("publication_info", {})
                authors = [author.get("name", "") for author in info.get("authors", []) if author.get("name")]
                resources = paper.get("resources") or []
                pdf_url = resources[0].get("link") if resources else None
                summary = info.get("summary") or ""
                year = re.search(r"\b(19|20)\d{2}\b", summary)
                papers.append(
                    {
                        "source_db": "Google Scholar (SerpAPI)",
                        # Scholar returns no DOI; an empty value is honest, a guess is not.
                        "doi": "",
                        "title": paper.get("title", ""),
                        "authors": authors,
                        "journal_conference": summary.split(" - ")[-1].strip() or None,
                        # Previously defaulted to 2024 when absent, inventing a year.
                        "year": int(year.group(0)) if year else None,
                        "pdf_url": pdf_url,
                        "landing_page_url": paper.get("link"),
                        "quartile_index": None,
                        "evidence_json": {"full_text_copy": classify_full_text_copy(pdf_url)},
                    }
                )
            return papers
        except Exception as exc:
            logger.error("Google Scholar SerpAPI crawler failed for %r: %s", query, exc)
            return []


# Hosts where the PDF is uploaded by an author or a user, not issued by the
# publisher. The text may be a preprint, an accepted manuscript or the final
# version, and nothing on the page proves which.
AUTHOR_UPLOAD_HOSTS = {
    "researchgate.net": "ResearchGate",
    "academia.edu": "Academia.edu",
}
PREPRINT_HOSTS = {
    "arxiv.org": "arXiv",
    "biorxiv.org": "bioRxiv",
    "medrxiv.org": "medRxiv",
    "ssrn.com": "SSRN",
    "osf.io": "OSF Preprints",
}


def classify_full_text_copy(url: str | None) -> dict | None:
    """Say what kind of copy a full-text link points at, from its host alone.

    Supervisors must not mistake an author-uploaded file for the version of
    record: it can differ in wording, pagination and even findings.
    """
    if not url:
        return None
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")

    def matches(domain: str) -> bool:
        return host == domain or host.endswith(f".{domain}")

    for domain, name in AUTHOR_UPLOAD_HOSTS.items():
        if matches(domain):
            return {
                "kind": "author_uploaded",
                "host": name,
                "label": f"Author-uploaded copy ({name}) - not the publisher's version of record",
            }
    for domain, name in PREPRINT_HOSTS.items():
        if matches(domain):
            return {"kind": "preprint", "host": name, "label": f"Preprint ({name}) - may differ from the published version"}
    return {"kind": "other", "host": host, "label": f"Full text hosted at {host} - version not confirmed"}


class PdfLinkParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.links: list[str] = []
        # Highwire `citation_pdf_url`: the publisher's own statement of where the
        # PDF lives, and more reliable than any "*.pdf" anchor on the page.
        self.citation_pdf_url: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "meta" and (attr_map.get("name") or "").lower() == "citation_pdf_url" and attr_map.get("content"):
            self.citation_pdf_url = self.citation_pdf_url or attr_map["content"]
            return
        if tag != "a":
            return
        href = attr_map.get("href")
        if href and ".pdf" in href.lower():
            self.links.append(href)


def _paper_from_crossref_item(item: dict) -> dict:
    doi = item.get("DOI") or ""
    links = item.get("link") or []
    return {
        "source_db": "Crossref",
        "doi": doi,
        "title": _first(item.get("title")) or "",
        "authors": [
            f"{author.get('given', '')} {author.get('family', '')}".strip()
            for author in item.get("author", [])
            if isinstance(author, dict)
        ],
        "journal_conference": _first(item.get("container-title")),
        "year": _publication_year(item),
        "pdf_url": _first_pdf_url(links) or (f"https://doi.org/{doi}" if doi else None),
        "quartile_index": None,
        "oa_status": None,
        "license": None,
        "landing_page_url": item.get("URL"),
        "evidence_json": {"source": "crossref", "is_referenced_by_count": item.get("is-referenced-by-count")},
    }


def _papers_from_arxiv_feed(xml_text: str, limit: int) -> list[dict]:
    namespace = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ElementTree.fromstring(xml_text)
    papers = []
    for entry in root.findall("atom:entry", namespace)[:limit]:
        title = _xml_text(entry.find("atom:title", namespace))
        entry_id = _xml_text(entry.find("atom:id", namespace))
        arxiv_id = entry_id.rsplit("/", 1)[-1] if entry_id else None
        pdf_url = None
        landing_url = entry_id
        for link in entry.findall("atom:link", namespace):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href")
            elif link.attrib.get("rel") == "alternate":
                landing_url = link.attrib.get("href") or landing_url
        published = _xml_text(entry.find("atom:published", namespace))
        doi = _xml_text(entry.find("arxiv:doi", namespace))
        authors = [
            _xml_text(author.find("atom:name", namespace))
            for author in entry.findall("atom:author", namespace)
            if _xml_text(author.find("atom:name", namespace))
        ]
        papers.append(
            {
                "source_db": "arXiv",
                "doi": doi,
                "title": " ".join((title or "").split()),
                "authors": authors,
                "journal_conference": "arXiv preprint",
                "year": _year_from_date(published),
                "abstract": " ".join((_xml_text(entry.find("atom:summary", namespace)) or "").split()) or None,
                "pdf_url": pdf_url or (f"https://arxiv.org/pdf/{arxiv_id}.pdf" if arxiv_id else None),
                "quartile_index": None,
                "oa_status": "gold",
                "license": _xml_text(entry.find("arxiv:license", namespace)),
                "landing_page_url": landing_url,
                "evidence_json": {
                    "source": "arxiv",
                    "arxiv_id": arxiv_id,
                    "published": published,
                    "categories": [
                        category.attrib.get("term")
                        for category in entry.findall("atom:category", namespace)
                        if category.attrib.get("term")
                    ],
                },
            }
        )
    return papers


def _paper_from_openalex_work(work: dict) -> dict:
    primary_location = work.get("primary_location") or {}
    source = primary_location.get("source") or {}
    open_access = work.get("open_access") or {}
    best_location = work.get("best_oa_location") or {}
    doi = (work.get("doi") or "").removeprefix("https://doi.org/")
    authors = [
        authorship.get("author", {}).get("display_name", "")
        for authorship in work.get("authorships", [])
        if authorship.get("author", {}).get("display_name")
    ]
    return {
        "source_db": "OpenAlex",
        "doi": doi,
        "title": work.get("display_name") or "",
        "authors": authors,
        "journal_conference": source.get("display_name"),
        "year": work.get("publication_year"),
        "abstract": _openalex_abstract(work.get("abstract_inverted_index")),
        "pdf_url": best_location.get("pdf_url") or open_access.get("oa_url"),
        "quartile_index": None,
        "oa_status": open_access.get("oa_status"),
        "license": best_location.get("license"),
        "landing_page_url": work.get("primary_location", {}).get("landing_page_url") or work.get("id"),
        "evidence_json": {
            "source": "openalex",
            "openalex_id": work.get("id"),
            "is_oa": open_access.get("is_oa"),
            "cited_by_count": work.get("cited_by_count"),
            "type": work.get("type"),
        },
    }


def _openalex_abstract(inverted: object) -> str | None:
    """OpenAlex ships abstracts as {word: [positions]}; rebuild the text."""
    if not isinstance(inverted, dict) or not inverted:
        return None
    positions = [(index, word) for word, indexes in inverted.items() for index in indexes if isinstance(index, int)]
    return " ".join(word for _, word in sorted(positions)) or None


def _doi_result_from_openalex_work(work: dict) -> dict:
    paper = _paper_from_openalex_work(work)
    return {
        "status": "valid",
        "doi": paper["doi"],
        "title": paper["title"],
        "authors": paper["authors"],
        "journal": paper["journal_conference"],
        "year": paper["year"],
        "publisher": None,
        "abstract": None,
        "pdf_url": paper["pdf_url"],
        "source_db": "OpenAlex",
        "oa_status": paper["oa_status"],
        "license": paper["license"],
        "landing_page_url": paper["landing_page_url"],
        "evidence_json": paper["evidence_json"],
    }


def _doi_result_from_unpaywall(payload: dict) -> dict:
    best_location = payload.get("best_oa_location") or {}
    return {
        "status": "valid",
        "doi": payload.get("doi"),
        "title": payload.get("title"),
        "authors": [],
        "journal": payload.get("journal_name"),
        "year": payload.get("year"),
        "publisher": payload.get("publisher"),
        "abstract": None,
        "pdf_url": best_location.get("url_for_pdf"),
        "source_db": "Unpaywall",
        "oa_status": payload.get("oa_status") or ("closed" if payload.get("is_oa") is False else None),
        "license": best_location.get("license"),
        "landing_page_url": best_location.get("url") or payload.get("doi_url"),
        "evidence_json": {
            "source": "unpaywall",
            "is_oa": payload.get("is_oa"),
            "genre": payload.get("genre"),
            "host_type": best_location.get("host_type"),
            "repository_institution": best_location.get("repository_institution"),
        },
    }


def merge_doi_results(*results: dict) -> dict:
    merged: dict = {"status": "invalid", "message": "DOI not found in configured sources", "evidence_json": {}}
    evidence: dict[str, dict] = {}
    failed_sources: list[str] = []
    for result in results:
        if not result:
            continue
        if result.get("status") != "valid":
            source = str(result.get("source_db") or "unknown").lower().replace(" ", "_")
            evidence[source] = {
                "status": result.get("status"),
                "message": result.get("message"),
            }
            if result.get("status") == "error":
                failed_sources.append(source)
            continue
        if merged["status"] != "valid":
            merged = {**result}
        else:
            for key in ("doi", "title", "journal", "year", "publisher", "abstract", "oa_status", "license"):
                merged[key] = merged.get(key) or result.get(key)
            if result.get("pdf_url") and (
                not merged.get("pdf_url")
                or result.get("source_db") in {"Unpaywall", "OpenAlex"}
                or str(merged.get("pdf_url", "")).startswith("https://doi.org/")
            ):
                merged["pdf_url"] = result["pdf_url"]
            if result.get("landing_page_url") and (
                not merged.get("landing_page_url") or result.get("source_db") in {"Unpaywall", "OpenAlex"}
            ):
                merged["landing_page_url"] = result["landing_page_url"]
            merged["authors"] = merged.get("authors") or result.get("authors") or []
        source = (result.get("source_db") or "unknown").lower().replace(" ", "_")
        evidence[source] = result.get("evidence_json") or {
            key: value
            for key, value in result.items()
            if key not in {"evidence_json", "abstract"}
        }
    if merged.get("status") == "valid":
        merged["source_db"] = "Crossref/OpenAlex/Unpaywall"
        merged["evidence_json"] = evidence
    elif failed_sources:
        merged = {
            "status": "error",
            "message": "DOI verification could not be completed because one or more academic sources failed. Retry later or route for human review.",
            "source_db": "/".join(failed_sources),
            "evidence_json": evidence,
        }
    else:
        merged["evidence_json"] = evidence
    return merged


def _first(values: object) -> str | None:
    if isinstance(values, list) and values:
        return str(values[0])
    return None


def _looks_like_full_text_pdf(url: str) -> bool:
    lowered = url.lower()
    if not lowered.startswith(("http://", "https://")):
        return False
    return lowered.endswith(".pdf") or "arxiv.org/pdf/" in lowered or "/pdf/" in lowered


def arxiv_abs_to_pdf_url(url: str) -> str:
    pdf_url = url.replace("arxiv.org/abs/", "arxiv.org/pdf/")
    return pdf_url if pdf_url.lower().endswith(".pdf") else f"{pdf_url}.pdf"


def _xml_text(element: ElementTree.Element | None) -> str | None:
    if element is None or element.text is None:
        return None
    return element.text.strip()


def _openalex_params() -> dict[str, str]:
    if settings.openalex_mailto:
        return {"mailto": settings.openalex_mailto}
    return {}


def _first_pdf_url(links: object) -> str | None:
    if not isinstance(links, list):
        return None
    for link in links:
        if isinstance(link, dict) and link.get("content-type") == "application/pdf":
            return link.get("URL")
    for link in links:
        if isinstance(link, dict) and link.get("URL"):
            return link.get("URL")
    return None


def _publication_year(work: dict) -> int | None:
    for key in ("published-print", "published-online", "published", "issued", "created"):
        date_parts = work.get(key, {}).get("date-parts")
        if isinstance(date_parts, list) and date_parts and date_parts[0]:
            year = date_parts[0][0]
            if isinstance(year, int):
                return year
    return None


def _year_from_date(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(value.split("-")[0])
    except ValueError:
        return None


def _strip_crossref_abstract(value: str) -> str | None:
    if not value:
        return None
    return value.replace("<jats:p>", "").replace("</jats:p>", " ").strip() or None
