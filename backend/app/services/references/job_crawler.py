import json
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import httpx
from psycopg import Connection

from app.core.config import settings
from app.schemas.crawler import CrawlerItemList, CrawlerJobCreate, CrawlerJobDetail
from app.services.parsing.markdown_converter import convert_to_markdown, write_markdown
from app.services.references.crossref import (
    CrossrefClient,
    CrossrefLookup,
    CrossrefWork,
    author_overlap,
    normalize_doi,
    title_similarity,
)

ACADEMIC_SOURCES = (
    "crossref",
    "doi",
    "scopus",
    "ieee_xplore",
    "acm_digital_library",
    "google_scholar",
)


@dataclass(frozen=True)
class AcademicSourceResult:
    source: str
    status: str
    request_url: str | None
    status_code: int | None
    exists_in_source: bool
    metadata: dict
    similarity: dict
    error_message: str | None
    pdf_urls: list[str]


def _new_id() -> str:
    return str(uuid4())


def run_crawler_job(connection: Connection, payload: CrawlerJobCreate) -> CrawlerJobDetail:
    sources = _normalized_sources(payload.sources)
    job_id = _new_id()
    request_json = payload.model_dump(mode="json")

    with connection.transaction():
        connection.execute(
            """
            INSERT INTO crawler_jobs (
              id,
              requested_by_user_id,
              trigger_source,
              status,
              requested_sources_json,
              request_json,
              download_pdfs
            )
            VALUES (%s, %s, %s, 'running', %s::jsonb, %s::jsonb, %s)
            """,
            (
                job_id,
                payload.requested_by_user_id,
                payload.trigger_source,
                json.dumps(sources),
                json.dumps(request_json),
                payload.download_pdfs,
            ),
        )

    try:
        for reference in payload.references:
            _crawl_reference(connection, job_id, reference.model_dump(), sources, payload.download_pdfs)
        status = "review_required"
    except Exception:
        status = "failed"
        raise
    finally:
        with connection.transaction():
            connection.execute(
                """
                UPDATE crawler_jobs
                SET status = %s,
                    completed_at = NOW(),
                    updated_at = NOW()
                WHERE id = %s
                """,
                (locals().get("status", "failed"), job_id),
            )

    return get_crawler_job(connection, job_id)


def get_crawler_job(connection: Connection, job_id: str) -> CrawlerJobDetail:
    job = connection.execute(
        """
        SELECT
          id,
          requested_by_user_id,
          trigger_source,
          status,
          requested_sources_json,
          request_json,
          download_pdfs,
          started_at,
          completed_at,
          created_at,
          updated_at
        FROM crawler_jobs
        WHERE id = %s
        """,
        (job_id,),
    ).fetchone()
    if job is None:
        raise KeyError(job_id)

    item_rows = connection.execute(
        """
        SELECT
          id,
          job_id,
          raw_text,
          title,
          authors_text,
          doi,
          publication_year,
          venue,
          status,
          existence_status,
          confidence,
          indexed_sources_json,
          similarity_json,
          input_reference_json,
          review_status,
          created_at
        FROM crawler_items
        WHERE job_id = %s
        ORDER BY created_at ASC
        """,
        (job_id,),
    ).fetchall()

    items = []
    for item in item_rows:
        source_results = connection.execute(
            """
            SELECT
              id,
              item_id,
              source,
              status,
              request_url,
              status_code,
              exists_in_source,
              metadata_json,
              similarity_json,
              error_message,
              created_at
            FROM crawler_source_results
            WHERE item_id = %s
            ORDER BY created_at ASC
            """,
            (item["id"],),
        ).fetchall()
        artifacts = connection.execute(
            """
            SELECT
              id,
              item_id,
              source,
              url,
              file_path,
              content_type,
              download_status,
              download_error,
              markdown_path,
              markdown_status,
              markdown_error,
              created_at
            FROM crawler_artifacts
            WHERE item_id = %s
            ORDER BY created_at ASC
            """,
            (item["id"],),
        ).fetchall()
        items.append(
            {
                **item,
                "confidence": float(item["confidence"]),
                "source_results": source_results,
                "artifacts": artifacts,
            }
        )

    return CrawlerJobDetail(**{**job, "items": items})


def list_crawler_items(
    connection: Connection,
    *,
    job_id: str | None = None,
    review_status: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> CrawlerItemList:
    where = []
    params: list[object] = []
    if job_id:
        where.append("job_id = %s")
        params.append(job_id)
    if review_status:
        where.append("review_status = %s")
        params.append(review_status)
    if status:
        where.append("status = %s")
        params.append(status)

    limit = max(1, min(limit, 200))
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    rows = connection.execute(
        f"""
        SELECT
          id,
          job_id,
          raw_text,
          title,
          authors_text,
          doi,
          publication_year,
          venue,
          status,
          existence_status,
          confidence,
          indexed_sources_json,
          similarity_json,
          input_reference_json,
          review_status,
          created_at
        FROM crawler_items
        {where_sql}
        ORDER BY created_at DESC
        LIMIT %s
        """,
        (*params, limit),
    ).fetchall()

    return CrawlerItemList(items=[_crawler_item_detail(connection, row) for row in rows])


def _crawler_item_detail(connection: Connection, item: dict) -> dict:
    source_results = connection.execute(
        """
        SELECT
          id,
          item_id,
          source,
          status,
          request_url,
          status_code,
          exists_in_source,
          metadata_json,
          similarity_json,
          error_message,
          created_at
        FROM crawler_source_results
        WHERE item_id = %s
        ORDER BY created_at ASC
        """,
        (item["id"],),
    ).fetchall()
    artifacts = connection.execute(
        """
        SELECT
          id,
          item_id,
          source,
          url,
          file_path,
          content_type,
          download_status,
          download_error,
          markdown_path,
          markdown_status,
          markdown_error,
          created_at
        FROM crawler_artifacts
        WHERE item_id = %s
        ORDER BY created_at ASC
        """,
        (item["id"],),
    ).fetchall()
    return {
        **item,
        "confidence": float(item["confidence"]),
        "source_results": source_results,
        "artifacts": artifacts,
    }


def _crawl_reference(
    connection: Connection,
    job_id: str,
    reference: dict,
    sources: list[str],
    download_pdfs: bool,
) -> None:
    source_results = [_search_source(source, reference) for source in sources]
    found_results = [result for result in source_results if result.exists_in_source]
    indexed_sources = [result.source for result in found_results]
    best_similarity = _best_similarity(source_results)
    confidence = _confidence(best_similarity, found_results)
    status = _item_status(source_results, confidence)
    existence_status = _existence_status(status)
    item_id = _new_id()

    with connection.transaction():
        connection.execute(
            """
            INSERT INTO crawler_items (
              id,
              job_id,
              raw_text,
              title,
              authors_text,
              doi,
              publication_year,
              venue,
              status,
              existence_status,
              confidence,
              indexed_sources_json,
              similarity_json,
              input_reference_json
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb)
            """,
            (
                item_id,
                job_id,
                reference["raw_text"],
                reference.get("title"),
                reference.get("authors_text"),
                normalize_doi(reference["doi"]) if reference.get("doi") else None,
                reference.get("publication_year"),
                reference.get("venue"),
                status,
                existence_status,
                confidence,
                json.dumps(indexed_sources),
                json.dumps(best_similarity),
                json.dumps(reference),
            ),
        )
        for result in source_results:
            connection.execute(
                """
                INSERT INTO crawler_source_results (
                  id,
                  item_id,
                  source,
                  status,
                  request_url,
                  status_code,
                  exists_in_source,
                  metadata_json,
                  similarity_json,
                  error_message
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s)
                """,
                (
                    _new_id(),
                    item_id,
                    result.source,
                    result.status,
                    result.request_url,
                    result.status_code,
                    result.exists_in_source,
                    json.dumps(result.metadata),
                    json.dumps(result.similarity),
                    result.error_message,
                ),
            )

    if download_pdfs:
        for result in found_results:
            for pdf_url in result.pdf_urls[:1]:
                _download_pdf_artifact(connection, job_id, item_id, result.source, pdf_url)


def _search_source(source: str, reference: dict) -> AcademicSourceResult:
    if source == "crossref":
        return _search_crossref(reference)
    if source == "doi":
        return _search_doi(reference)
    return AcademicSourceResult(
        source=source,
        status="not_configured",
        request_url=None,
        status_code=None,
        exists_in_source=False,
        metadata={},
        similarity={},
        error_message=f"{source} connector is not configured. Add credentials and source terms before enabling.",
        pdf_urls=[],
    )


def _search_crossref(reference: dict) -> AcademicSourceResult:
    client = CrossrefClient()
    lookup = (
        client.lookup_by_doi(reference["doi"])
        if reference.get("doi")
        else client.lookup_by_bibliographic_text(reference["raw_text"])
    )
    return _source_result_from_crossref_lookup("crossref", reference, lookup)


def _search_doi(reference: dict) -> AcademicSourceResult:
    if not reference.get("doi"):
        return AcademicSourceResult(
            source="doi",
            status="not_found",
            request_url=None,
            status_code=None,
            exists_in_source=False,
            metadata={},
            similarity={},
            error_message="No DOI was supplied for DOI resolver lookup.",
            pdf_urls=[],
        )
    lookup = CrossrefClient().lookup_by_doi(reference["doi"])
    return _source_result_from_crossref_lookup("doi", reference, lookup)


def _source_result_from_crossref_lookup(
    source: str,
    reference: dict,
    lookup: CrossrefLookup,
) -> AcademicSourceResult:
    if lookup.error_message:
        return AcademicSourceResult(
            source=source,
            status="lookup_failed",
            request_url=lookup.request_url,
            status_code=lookup.status_code,
            exists_in_source=False,
            metadata={},
            similarity={},
            error_message=lookup.error_message,
            pdf_urls=[],
        )
    if lookup.work is None:
        return AcademicSourceResult(
            source=source,
            status="not_found",
            request_url=lookup.request_url,
            status_code=lookup.status_code,
            exists_in_source=False,
            metadata={},
            similarity={},
            error_message=None,
            pdf_urls=[],
        )
    similarity = _similarity(reference, lookup.work)
    return AcademicSourceResult(
        source=source,
        status="found",
        request_url=lookup.request_url,
        status_code=lookup.status_code,
        exists_in_source=True,
        metadata=_work_metadata(lookup.work),
        similarity=similarity,
        error_message=None,
        pdf_urls=_pdf_urls_from_crossref(lookup.work.raw),
    )


def _download_pdf_artifact(
    connection: Connection,
    job_id: str,
    item_id: str,
    source: str,
    url: str,
) -> None:
    artifact_id = _new_id()
    if not url.lower().startswith("https://"):
        _insert_artifact(connection, artifact_id, item_id, source, url, None, None, "skipped", "Only HTTPS PDF URLs are downloaded.", None, "pending", None)
        return

    target_dir = settings.upload_dir / "crawler" / job_id / item_id
    target_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = target_dir / f"{artifact_id}.pdf"
    markdown_path = target_dir / f"{artifact_id}.md"

    try:
        with httpx.Client(timeout=settings.crossref_timeout_seconds, follow_redirects=True) as client:
            response = client.get(url)
        content_type = response.headers.get("content-type")
        response.raise_for_status()
        if "pdf" not in (content_type or "").lower() and not url.lower().endswith(".pdf"):
            _insert_artifact(connection, artifact_id, item_id, source, url, None, content_type, "skipped", "URL did not return a PDF content type.", None, "pending", None)
            return
        pdf_path.write_bytes(response.content)
    except Exception as exc:
        _insert_artifact(connection, artifact_id, item_id, source, url, None, None, "failed", f"{exc.__class__.__name__}: {exc}", None, "pending", None)
        return

    try:
        conversion = convert_to_markdown(pdf_path, original_filename=pdf_path.name, mime_type="application/pdf")
        write_markdown(markdown_path, conversion)
        _insert_artifact(connection, artifact_id, item_id, source, url, pdf_path, content_type, "downloaded", None, markdown_path, "converted", None)
    except Exception as exc:
        _insert_artifact(connection, artifact_id, item_id, source, url, pdf_path, content_type, "downloaded", None, None, "failed", f"{exc.__class__.__name__}: {exc}")


def _insert_artifact(
    connection: Connection,
    artifact_id: str,
    item_id: str,
    source: str,
    url: str,
    file_path: Path | None,
    content_type: str | None,
    download_status: str,
    download_error: str | None,
    markdown_path: Path | None,
    markdown_status: str,
    markdown_error: str | None,
) -> None:
    with connection.transaction():
        connection.execute(
            """
            INSERT INTO crawler_artifacts (
              id,
              item_id,
              source,
              url,
              file_path,
              content_type,
              download_status,
              download_error,
              markdown_path,
              markdown_status,
              markdown_error
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                artifact_id,
                item_id,
                source,
                url,
                str(file_path) if file_path else None,
                content_type,
                download_status,
                download_error,
                str(markdown_path) if markdown_path else None,
                markdown_status,
                markdown_error,
            ),
        )


def _normalized_sources(sources: list[str]) -> list[str]:
    normalized = []
    for source in sources:
        cleaned = source.strip().lower()
        if cleaned not in ACADEMIC_SOURCES:
            continue
        if cleaned not in normalized:
            normalized.append(cleaned)
    return normalized or ["crossref"]


def _similarity(reference: dict, work: CrossrefWork) -> dict:
    doi_match = bool(
        reference.get("doi")
        and work.doi
        and normalize_doi(reference["doi"]) == normalize_doi(work.doi)
    )
    return {
        "doi_match": doi_match,
        "title_similarity": round(title_similarity(reference.get("title"), work.title), 3),
        "author_overlap": round(author_overlap(reference.get("authors_text"), work.authors_text), 3),
        "publication_year_match": bool(reference.get("publication_year") and work.publication_year == reference.get("publication_year")),
        "publication_year_conflict": bool(reference.get("publication_year") and work.publication_year and work.publication_year != reference.get("publication_year")),
    }


def _best_similarity(results: list[AcademicSourceResult]) -> dict:
    similarities = [result.similarity for result in results if result.similarity]
    if not similarities:
        return {}
    return max(
        similarities,
        key=lambda item: (
            int(bool(item.get("doi_match"))),
            float(item.get("title_similarity") or 0),
            float(item.get("author_overlap") or 0),
        ),
    )


def _confidence(similarity: dict, found_results: list[AcademicSourceResult]) -> float:
    if not found_results:
        return 0.0
    confidence = 0.12
    if similarity.get("doi_match"):
        confidence += 0.58
    confidence += float(similarity.get("title_similarity") or 0) * 0.22
    confidence += float(similarity.get("author_overlap") or 0) * 0.08
    if similarity.get("publication_year_match"):
        confidence += 0.08
    if similarity.get("publication_year_conflict"):
        confidence -= 0.2
    return round(max(0.0, min(confidence, 0.99)), 3)


def _item_status(results: list[AcademicSourceResult], confidence: float) -> str:
    if any(result.status == "lookup_failed" for result in results):
        return "lookup_failed"
    if not any(result.exists_in_source for result in results):
        return "not_found"
    if any(result.similarity.get("publication_year_conflict") for result in results if result.similarity):
        return "conflict"
    return "found" if confidence >= 0.82 else "uncertain"


def _existence_status(status: str) -> str:
    return {
        "found": "exists",
        "not_found": "missing",
        "uncertain": "uncertain",
        "conflict": "conflicting",
        "lookup_failed": "lookup_failed",
    }[status]


def _work_metadata(work: CrossrefWork) -> dict:
    return {
        "doi": work.doi,
        "title": work.title,
        "authors_text": work.authors_text,
        "publication_year": work.publication_year,
        "venue": work.venue,
    }


def _pdf_urls_from_crossref(raw: dict) -> list[str]:
    links = raw.get("link")
    if not isinstance(links, list):
        return []
    urls = []
    for link in links:
        if not isinstance(link, dict):
            continue
        url = str(link.get("URL") or "")
        content_type = str(link.get("content-type") or "")
        if url and ("pdf" in content_type.lower() or url.lower().endswith(".pdf")):
            urls.append(url)
    return urls
