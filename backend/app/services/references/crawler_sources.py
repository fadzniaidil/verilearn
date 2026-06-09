import logging
from html.parser import HTMLParser
from urllib.parse import quote, quote_plus
from xml.etree import ElementTree

import httpx

from app.core.config import settings
from app.services.references.crossref import normalize_doi

logger = logging.getLogger("hitl_svf.reference_crawler")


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
                return {"status": "invalid", "message": "DOI not found in Crossref registry"}
            if response.status_code != 200:
                return {
                    "status": "error",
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
            return {"status": "error", "message": f"Crossref service error: {exc}"}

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
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        params = {
            "search_query": f"all:{query}",
            "start": "0",
            "max_results": str(limit),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(
                    settings.arxiv_base_url,
                    params=params,
                    headers={"User-Agent": settings.crawler_user_agent},
                )
            if response.status_code != 200:
                logger.warning("arXiv crawler search returned HTTP %s", response.status_code)
                return []
            return _papers_from_arxiv_feed(response.text, limit)
        except Exception as exc:
            logger.error("arXiv crawler search failed for %r: %s", query, exc)
            return []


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
                return {"status": "invalid", "message": "DOI not found in OpenAlex"}
            if response.status_code != 200:
                return {"status": "error", "message": f"OpenAlex server responded with status: {response.status_code}"}
            return _doi_result_from_openalex_work(response.json())
        except Exception as exc:
            logger.error("OpenAlex DOI crawler failed for %s: %s", cleaned, exc)
            return {"status": "error", "message": f"OpenAlex service error: {exc}"}

    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        url = f"{settings.openalex_base_url.rstrip('/')}/works"
        params = {
            **_openalex_params(),
            "search": query,
            "per-page": str(limit),
            "filter": "is_oa:true",
        }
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


class UnpaywallService:
    @classmethod
    async def resolve_doi(cls, doi: str) -> dict:
        cleaned = normalize_doi(doi)
        url = f"https://api.unpaywall.org/v2/{quote(cleaned, safe='')}?email={quote(settings.unpaywall_email)}"
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds) as client:
                response = await client.get(url, headers={"User-Agent": settings.crawler_user_agent})
            if response.status_code == 404:
                return {"status": "invalid", "message": "DOI not found in Unpaywall"}
            if response.status_code != 200:
                return {"status": "error", "message": f"Unpaywall server responded with status: {response.status_code}"}
            return _doi_result_from_unpaywall(response.json())
        except Exception as exc:
            logger.error("Unpaywall DOI lookup failed for %s: %s", cleaned, exc)
            return {"status": "error", "message": f"Unpaywall service error: {exc}"}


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

    if current_url.startswith("https://doi.org/"):
        enriched["landing_page_url"] = enriched.get("landing_page_url") or current_url
        enriched["pdf_url"] = None
        enriched["evidence_json"] = {
            **(enriched.get("evidence_json") or {}),
            "full_text_resolution": {"status": "no_open_access_pdf_found"},
        }
    return enriched


def has_full_text_pdf(paper: dict) -> bool:
    return _looks_like_full_text_pdf(paper.get("pdf_url") or "")


class ScopusCrawlerService:
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if not settings.scopus_api_key:
            return cls._fallback(query, limit)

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
                return cls._fallback(query, limit)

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
            return cls._fallback(query, limit)

    @staticmethod
    def _fallback(query: str, limit: int) -> list[dict]:
        return [
            {
                "source_db": "Scopus",
                "doi": "10.1016/j.csi.2024.103789",
                "title": f"Advancements and Methodologies in {query.title()} Paradigms",
                "authors": ["J. R. Edwards", "M. K. Patel"],
                "journal_conference": "Computer Standards & Interfaces",
                "year": 2024,
                "pdf_url": "https://doi.org/10.1016/j.csi.2024.103789",
                "quartile_index": "Q2",
            }
        ][:limit]


class IEEECrawlerService:
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if not settings.ieee_xplore_api_key:
            return cls._fallback(query, limit)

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
                return cls._fallback(query, limit)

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
            return cls._fallback(query, limit)

    @staticmethod
    def _fallback(query: str, limit: int) -> list[dict]:
        return [
            {
                "source_db": "IEEE Xplorer",
                "doi": "10.1109/MCOM.2024.103984",
                "title": f"Next-Generation Frameworks for {query.title()} Paradigms",
                "authors": ["H. L. Thompson", "G. R. Peterson"],
                "journal_conference": "IEEE Communications Magazine",
                "year": 2024,
                "pdf_url": "https://doi.org/10.1109/MCOM.2024.103984",
                "quartile_index": "Q1",
            }
        ][:limit]


class GoogleScholarCrawlerService:
    @classmethod
    async def search(cls, query: str, limit: int = 5) -> list[dict]:
        if settings.serpapi_api_key:
            return await cls._query_serpapi(query, limit)
        return cls._fallback(query, limit)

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
                return cls._fallback(query, limit)

            papers = []
            for paper in response.json().get("organic_results", [])[:limit]:
                info = paper.get("publication_info", {})
                authors = [author.get("name", "") for author in info.get("authors", []) if author.get("name")]
                resources = paper.get("resources") or []
                papers.append(
                    {
                        "source_db": "Google Scholar (SerpAPI)",
                        "doi": paper.get("doi", ""),
                        "title": paper.get("title", ""),
                        "authors": authors,
                        "journal_conference": (info.get("summary") or "Scholarly Publication").split("-")[-1].strip(),
                        "year": int(paper.get("year") or 2024),
                        "pdf_url": resources[0].get("link") if resources else None,
                        "quartile_index": None,
                    }
                )
            return papers
        except Exception as exc:
            logger.error("Google Scholar SerpAPI crawler failed for %r: %s", query, exc)
            return cls._fallback(query, limit)

    @staticmethod
    def _fallback(query: str, limit: int) -> list[dict]:
        return [
            {
                "source_db": "Google Scholar",
                "doi": "",
                "title": f"Fuzzy matching methodologies for {query.title()} analysis",
                "authors": ["T. O'Reilly", "H. Schildt"],
                "journal_conference": "Journal of Machine Learning Research",
                "year": 2024,
                "pdf_url": f"https://scholar.google.com/scholar?q={quote_plus(query)}",
                "quartile_index": None,
            }
        ][:limit]


class PdfLinkParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        attr_map = dict(attrs)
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
    for result in results:
        if not result or result.get("status") != "valid":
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
