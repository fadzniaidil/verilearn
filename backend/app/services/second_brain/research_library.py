import json
import re
from uuid import uuid4

from psycopg import Connection

from app.schemas.research_library import (
    ResearchLibraryCandidate,
    ResearchLibraryCandidateList,
    ResearchLibraryPaper,
    ResearchLibraryPaperList,
    ResearchLibraryContentVersion,
    ResearchLibraryCatalogue,
    ResearchLibraryCataloguePaper,
)


def normalize_doi(value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip().lower()
    normalized = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", normalized)
    return normalized.rstrip(". ,;") or None


def list_ingestion_candidates(connection: Connection) -> ResearchLibraryCandidateList:
    rows = connection.execute(
        """
        SELECT
          rcp.id, rcp.doi, rcp.title, rcp.authors_json AS authors,
          rcp.journal_conference, rcp.publication_year, rcp.source_db,
          rcp.oa_status, rcp.license, rcp.downloaded_at,
          (rlp.id IS NOT NULL) AS already_ingested
        FROM reference_crawler_papers rcp
        LEFT JOIN research_library_papers rlp ON rlp.crawler_paper_id = rcp.id
        ORDER BY rcp.last_seen_at DESC, rcp.title
        """
    ).fetchall()
    return ResearchLibraryCandidateList(items=[ResearchLibraryCandidate(**row) for row in rows])


def list_library_papers(connection: Connection) -> ResearchLibraryPaperList:
    rows = connection.execute(_LIBRARY_SELECT + " ORDER BY rlp.created_at DESC").fetchall()
    return ResearchLibraryPaperList(
        items=[_paper_with_latest_content(connection, ResearchLibraryPaper(**row)) for row in rows]
    )


def list_library_catalogue(connection: Connection) -> ResearchLibraryCatalogue:
    papers = list_library_papers(connection).items
    return ResearchLibraryCatalogue(
        items=[
            ResearchLibraryCataloguePaper(
                id=paper.id,
                normalized_doi=paper.normalized_doi,
                title=paper.title,
                authors=paper.authors,
                journal_conference=paper.journal_conference,
                publication_year=paper.publication_year,
                source_dbs=paper.source_dbs,
                oa_status=paper.oa_status,
                license=paper.license,
                ingestion_status=paper.ingestion_status,
                review_status=paper.review_status,
                linked_reference_count=paper.linked_reference_count,
                source_count=paper.source_count,
                content_status=(
                    paper.latest_content.extraction_status
                    if paper.latest_content
                    else "metadata_only"
                ),
                content_version=(paper.latest_content.version_number if paper.latest_content else None),
                parser_engine=(paper.latest_content.parser_engine if paper.latest_content else None),
                created_at=paper.created_at,
            )
            for paper in papers
        ]
    )


def ingest_crawler_paper(
    connection: Connection,
    crawler_paper_id: str,
    admin_user_id: str,
) -> ResearchLibraryPaper:
    crawler = connection.execute(
        "SELECT * FROM reference_crawler_papers WHERE id = %s FOR UPDATE",
        (crawler_paper_id,),
    ).fetchone()
    if crawler is None:
        raise KeyError(crawler_paper_id)

    normalized_doi = normalize_doi(crawler["doi"])
    with connection.transaction():
        existing_source = connection.execute(
            "SELECT research_library_paper_id AS id FROM research_library_sources WHERE crawler_paper_id = %s",
            (crawler_paper_id,),
        ).fetchone()
        if existing_source:
            return get_library_paper(connection, existing_source["id"])

        existing_paper = None
        if normalized_doi:
            existing_paper = connection.execute(
                "SELECT id FROM research_library_papers WHERE normalized_doi = %s",
                (normalized_doi,),
            ).fetchone()
        paper_id = existing_paper["id"] if existing_paper else str(uuid4())
        if not existing_paper:
            ingestion_status = (
                "ready"
                if normalized_doi and (crawler["oa_status"] or crawler["license"] or crawler["file_path"])
                else "needs_review"
            )
            connection.execute(
                """
                INSERT INTO research_library_papers (
                  id, normalized_doi, title, authors_json, journal_conference,
                  publication_year, oa_status, license, landing_page_url, pdf_url,
                  file_path, ingestion_status, ingested_by_user_id, source_evidence_json
                )
                VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    paper_id, normalized_doi, crawler["title"],
                    json.dumps(crawler["authors_json"] or []), crawler["journal_conference"],
                    crawler["publication_year"], crawler["oa_status"], crawler["license"],
                    crawler["landing_page_url"], crawler["pdf_url"], crawler["file_path"],
                    ingestion_status, admin_user_id, json.dumps(crawler["evidence_json"] or {}),
                ),
            )
        connection.execute(
            """
            INSERT INTO research_library_sources (
              id, research_library_paper_id, crawler_paper_id, source_db, evidence_snapshot_json
            ) VALUES (%s, %s, %s, %s, %s::jsonb)
            """,
            (
                str(uuid4()), paper_id, crawler_paper_id, crawler["source_db"],
                json.dumps(crawler["evidence_json"] or {}),
            ),
        )
        if normalized_doi:
            reference_rows = connection.execute(
                "SELECT id FROM document_references WHERE LOWER(doi) = %s",
                (normalized_doi,),
            ).fetchall()
            for reference in reference_rows:
                connection.execute(
                    """
                    INSERT INTO research_library_reference_links (
                      id, research_library_paper_id, reference_id, match_method, match_confidence
                    ) VALUES (%s, %s, %s, 'exact_doi', 1.0)
                    ON CONFLICT (research_library_paper_id, reference_id) DO NOTHING
                    """,
                    (str(uuid4()), paper_id, reference["id"]),
                )
        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            ) VALUES (%s, %s, 'research_library_paper', %s, 'crawler_paper_ingested', %s::jsonb)
            """,
            (
                str(uuid4()), admin_user_id, paper_id,
                json.dumps({"crawler_paper_id": crawler_paper_id, "normalized_doi": normalized_doi}),
            ),
        )
    return get_library_paper(connection, paper_id)


def get_library_paper(connection: Connection, paper_id: str) -> ResearchLibraryPaper:
    row = connection.execute(
        "SELECT * FROM (" + _LIBRARY_SELECT + ") AS library_paper WHERE id = %s",
        (paper_id,),
    ).fetchone()
    if row is None:
        raise KeyError(paper_id)
    return _paper_with_latest_content(connection, ResearchLibraryPaper(**row))


def _paper_with_latest_content(
    connection: Connection,
    paper: ResearchLibraryPaper,
) -> ResearchLibraryPaper:
    row = connection.execute(
        """
        SELECT id, research_library_paper_id, version_number, source_sha256,
               source_size_bytes, extraction_status, parser_engine, parser_warnings,
               extraction_error, created_by_user_id, created_at
        FROM research_library_content_versions
        WHERE research_library_paper_id = %s
        ORDER BY version_number DESC LIMIT 1
        """,
        (paper.id,),
    ).fetchone()
    latest = ResearchLibraryContentVersion(**row) if row else None
    return paper.model_copy(update={"latest_content": latest})


_LIBRARY_SELECT = """
SELECT
  rlp.id, rlp.normalized_doi, rlp.title,
  rlp.authors_json AS authors, rlp.journal_conference, rlp.publication_year,
  ARRAY_AGG(DISTINCT rls.source_db ORDER BY rls.source_db) AS source_dbs,
  rlp.oa_status, rlp.license, rlp.landing_page_url, rlp.pdf_url,
  rlp.ingestion_status, rlp.review_status, rlp.ingested_by_user_id,
  rlp.created_at, rlp.updated_at,
  COUNT(DISTINCT rlrl.reference_id)::int AS linked_reference_count,
  COUNT(DISTINCT rls.id)::int AS source_count
FROM research_library_papers rlp
JOIN research_library_sources rls ON rls.research_library_paper_id = rlp.id
LEFT JOIN research_library_reference_links rlrl ON rlrl.research_library_paper_id = rlp.id
GROUP BY rlp.id
"""
