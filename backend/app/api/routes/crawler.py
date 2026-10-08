import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg import Connection

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.crawler import (
    CrawlerDoiResult,
    CrawlerDownloadRequest,
    CrawlerDownloadResult,
    CrawlerPaperResult,
    CrawlerSearchRequest,
)
from app.services.references.crawler_repository import save_crawler_paper
from app.services.references.crawler_sources import (
    ArxivCrawlerService,
    CrawlerCrossrefService,
    GoogleScholarCrawlerService,
    IEEECrawlerService,
    OpenAlexCrawlerService,
    ScopusCrawlerService,
    SpringerCrawlerService,
    UnpaywallService,
    has_full_text_pdf,
    merge_doi_results,
    prefer_full_text_pdf,
)
from app.services.references.pdf_downloader import PDFDownloader

logger = logging.getLogger("verilearn.api.crawler")
router = APIRouter(prefix="/v1/crawl", tags=["crawlers"])

# The crawler calls external academic APIs on the institution's behalf and writes
# downloaded files to disk, so it is not an anonymous surface: an open endpoint
# is both a quota drain against keyed sources and an open file-fetching proxy.
# It is a supervisor and admin research tool.
CRAWLER_ROLES = frozenset({"supervisor", "admin"})


def _require_crawler_access(user: AuthUser) -> None:
    if user.role not in CRAWLER_ROLES:
        raise HTTPException(status_code=403, detail="This role cannot use the reference crawler.")


@router.post("/search", response_model=list[CrawlerPaperResult])
async def search_papers(
    request: CrawlerSearchRequest,
    current_user: AuthUser = Depends(get_current_user),
) -> list[CrawlerPaperResult]:
    _require_crawler_access(current_user)
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Search query cannot be empty")

    tasks = []
    if "Crossref" in request.platforms:
        tasks.append(CrawlerCrossrefService.search_citation(request.query, limit=request.limit))
    if "arXiv" in request.platforms:
        tasks.append(ArxivCrawlerService.search(request.query, limit=request.limit))
    if "OpenAlex" in request.platforms:
        tasks.append(OpenAlexCrawlerService.search(request.query, limit=request.limit))
    if "Scopus" in request.platforms:
        tasks.append(ScopusCrawlerService.search(request.query, limit=request.limit))
    if "IEEE Xplorer" in request.platforms:
        tasks.append(IEEECrawlerService.search(request.query, limit=request.limit))
    if "Springer Nature" in request.platforms:
        tasks.append(SpringerCrawlerService.search(request.query, limit=request.limit))
    if "Google Scholar" in request.platforms:
        tasks.append(GoogleScholarCrawlerService.search(request.query, limit=request.limit))

    if not tasks:
        raise HTTPException(status_code=400, detail="At least one target search platform must be selected")

    crawled_lists = await asyncio.gather(*tasks, return_exceptions=True)
    papers = _deduplicate_papers(crawled_lists)
    papers = await _prefer_full_text_papers(papers)
    if request.full_text_only:
        papers = [paper for paper in papers if has_full_text_pdf(paper)]
    return [_to_paper_result(paper) for paper in papers]


@router.get("/doi", response_model=CrawlerDoiResult)
async def resolve_doi(
    doi: str = Query(..., description="DOI of the academic paper"),
    current_user: AuthUser = Depends(get_current_user),
) -> CrawlerDoiResult:
    _require_crawler_access(current_user)
    crossref_result, openalex_result, unpaywall_result = await asyncio.gather(
        CrawlerCrossrefService.resolve_doi(doi),
        OpenAlexCrawlerService.resolve_doi(doi),
        UnpaywallService.resolve_doi(doi),
    )
    result = merge_doi_results(crossref_result, openalex_result, unpaywall_result)
    if result["status"] == "invalid":
        raise HTTPException(status_code=404, detail=result["message"])
    if result["status"] == "error":
        raise HTTPException(status_code=502, detail=result["message"])
    return CrawlerDoiResult(**result)


@router.post("/download", response_model=CrawlerDownloadResult)
async def download_paper_pdf(
    request: CrawlerDownloadRequest,
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> CrawlerDownloadResult:
    _require_crawler_access(current_user)
    if not request.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid URL format. Must start with http:// or https://")

    result = await PDFDownloader.download_pdf(request.url, request.title)
    if result["status"] != "success":
        return CrawlerDownloadResult(**result, saved_to_database=False)

    metadata = {
        "title": request.title,
        "pdf_url": result.get("url") or request.url,
        "filepath": result.get("filepath"),
        "file_size_bytes": result.get("file_size_bytes"),
        "doi": request.doi or PDFDownloader.extract_doi(request.url) or PDFDownloader.extract_doi(result.get("url", "")),
        "authors": request.authors,
        "journal_conference": request.journal_conference,
        "year": request.year,
        "source_db": request.source_db,
        "quartile_index": request.quartile_index,
        "oa_status": result.get("oa_status"),
        "license": result.get("license"),
        "landing_page_url": result.get("landing_page_url"),
        "evidence_json": result.get("evidence_json", {}),
    }
    await _enrich_metadata_from_doi(metadata)
    saved = save_crawler_paper(connection, metadata)
    return CrawlerDownloadResult(**result, saved_to_database=saved)


async def _enrich_metadata_from_doi(metadata: dict) -> None:
    if not metadata["doi"]:
        return
    try:
        crossref_result, openalex_result, unpaywall_result = await asyncio.gather(
            CrawlerCrossrefService.resolve_doi(metadata["doi"]),
            OpenAlexCrawlerService.resolve_doi(metadata["doi"]),
            UnpaywallService.resolve_doi(metadata["doi"]),
        )
        doi_result = merge_doi_results(crossref_result, openalex_result, unpaywall_result)
    except Exception as exc:
        logger.warning("Optional crawler metadata enrichment failed: %s", exc)
        return
    if doi_result.get("status") != "valid":
        return
    metadata["title"] = doi_result.get("title") or metadata["title"]
    metadata["authors"] = doi_result.get("authors") or metadata["authors"]
    metadata["journal_conference"] = doi_result.get("journal") or metadata["journal_conference"]
    metadata["year"] = doi_result.get("year") or metadata["year"]
    metadata["oa_status"] = doi_result.get("oa_status") or metadata.get("oa_status")
    metadata["license"] = doi_result.get("license") or metadata.get("license")
    metadata["landing_page_url"] = doi_result.get("landing_page_url") or metadata.get("landing_page_url")
    metadata["evidence_json"] = {
        **(metadata.get("evidence_json") or {}),
        "doi_enrichment": doi_result.get("evidence_json", {}),
    }
    if not metadata["source_db"] or metadata["source_db"] == "Manual Download":
        metadata["source_db"] = doi_result.get("source_db") or "Crossref/OpenAlex/Unpaywall"


def _deduplicate_papers(crawled_lists: list[object]) -> list[dict]:
    papers: list[dict] = []
    seen_titles: set[str] = set()
    seen_dois: set[str] = set()

    for paper_list in crawled_lists:
        if isinstance(paper_list, Exception):
            logger.error("Search task returned exception: %s", paper_list)
            continue
        if not isinstance(paper_list, list):
            continue
        for paper in paper_list:
            title_norm = (paper.get("title") or "").strip().lower()
            doi_norm = (paper.get("doi") or "").strip().lower()
            if not title_norm or title_norm in seen_titles:
                continue
            if doi_norm and doi_norm in seen_dois:
                continue
            seen_titles.add(title_norm)
            if doi_norm:
                seen_dois.add(doi_norm)
            papers.append(paper)
    return papers


async def _prefer_full_text_papers(papers: list[dict]) -> list[dict]:
    enriched = await asyncio.gather(
        *(prefer_full_text_pdf(paper) for paper in papers),
        return_exceptions=True,
    )
    results = []
    for index, paper in enumerate(enriched):
        if isinstance(paper, Exception):
            logger.warning("Full-text URL enrichment failed: %s", paper)
            results.append(papers[index])
        else:
            results.append(paper)
    return results


def _to_paper_result(paper: dict) -> CrawlerPaperResult:
    return CrawlerPaperResult(
        source_db=paper.get("source_db") or "Unknown",
        doi=paper.get("doi") or None,
        title=paper.get("title") or "",
        authors=paper.get("authors") or [],
        journal_conference=paper.get("journal_conference"),
        year=paper.get("year"),
        pdf_url=paper.get("pdf_url"),
        quartile_index=paper.get("quartile_index"),
        oa_status=paper.get("oa_status"),
        license=paper.get("license"),
        landing_page_url=paper.get("landing_page_url"),
        evidence_json=paper.get("evidence_json") or {},
    )
