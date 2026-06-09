import json
from uuid import uuid4

from psycopg import Connection


def save_crawler_paper(connection: Connection, paper: dict) -> bool:
    title = (paper.get("title") or "").strip()
    if not title:
        return False

    paper_id = str(uuid4())
    doi = (paper.get("doi") or "").strip() or None
    authors = paper.get("authors") or []
    evidence = paper.get("evidence_json") or {}

    with connection.transaction():
        existing = None
        if doi:
            existing = connection.execute(
                "SELECT id FROM reference_crawler_papers WHERE LOWER(doi) = LOWER(%s)",
                (doi,),
            ).fetchone()
        if existing is None:
            existing = connection.execute(
                "SELECT id FROM reference_crawler_papers WHERE LOWER(title) = LOWER(%s)",
                (title,),
            ).fetchone()

        if existing:
            paper_id = existing["id"]
            connection.execute(
                """
                UPDATE reference_crawler_papers
                SET
                  doi = COALESCE(%s, doi),
                  title = %s,
                  authors_json = %s::jsonb,
                  journal_conference = %s,
                  publication_year = %s,
                  pdf_url = %s,
                  file_path = %s,
                  file_size_bytes = %s,
                  source_db = %s,
                  quartile_index = %s,
                  oa_status = %s,
                  license = %s,
                  landing_page_url = %s,
                  evidence_json = %s::jsonb,
                  downloaded_at = CASE WHEN %s::text IS NOT NULL THEN NOW() ELSE downloaded_at END,
                  last_seen_at = NOW()
                WHERE id = %s
                """,
                (
                    doi,
                    title,
                    json.dumps(authors),
                    paper.get("journal_conference"),
                    paper.get("year"),
                    paper.get("pdf_url"),
                    paper.get("filepath"),
                    paper.get("file_size_bytes"),
                    paper.get("source_db") or "Manual Download",
                    paper.get("quartile_index"),
                    paper.get("oa_status"),
                    paper.get("license"),
                    paper.get("landing_page_url"),
                    json.dumps(evidence),
                    paper.get("filepath"),
                    paper_id,
                ),
            )
            action = "updated_reference_crawler_paper"
        else:
            connection.execute(
                """
                INSERT INTO reference_crawler_papers (
                  id,
                  doi,
                  title,
                  authors_json,
                  journal_conference,
                  publication_year,
                  pdf_url,
                  file_path,
                  file_size_bytes,
                  source_db,
                  quartile_index,
                  oa_status,
                  license,
                  landing_page_url,
                  evidence_json,
                  downloaded_at
                )
                VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, CASE WHEN %s::text IS NOT NULL THEN NOW() ELSE NULL END)
                """,
                (
                    paper_id,
                    doi,
                    title,
                    json.dumps(authors),
                    paper.get("journal_conference"),
                    paper.get("year"),
                    paper.get("pdf_url"),
                    paper.get("filepath"),
                    paper.get("file_size_bytes"),
                    paper.get("source_db") or "Manual Download",
                    paper.get("quartile_index"),
                    paper.get("oa_status"),
                    paper.get("license"),
                    paper.get("landing_page_url"),
                    json.dumps(evidence),
                    paper.get("filepath"),
                ),
            )
            action = "created_reference_crawler_paper"

        connection.execute(
            """
            INSERT INTO audit_events (
              id, actor_user_id, entity_type, entity_id, action, details_json
            )
            VALUES (%s, NULL, 'reference_crawler_paper', %s, %s, %s::jsonb)
            """,
            (
                str(uuid4()),
                paper_id,
                action,
                json.dumps(
                    {
                        "doi": doi,
                        "title": title,
                        "source_db": paper.get("source_db") or "Manual Download",
                        "oa_status": paper.get("oa_status"),
                        "license": paper.get("license"),
                        "has_downloaded_file": bool(paper.get("filepath")),
                    }
                ),
            ),
        )

    return True
