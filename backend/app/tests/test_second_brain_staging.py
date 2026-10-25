"""Staging a paper for the Second Brain: approval-only, PDF-only, once per DOI."""

import asyncio
import json
import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.config import settings
from app.db.connection import get_connection
from app.services.second_brain import staging
from app.services.second_brain.staging import StagingError, stage_reference_paper

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")
PDF = b"%PDF-1.7\n fake but well-formed enough\n%%EOF"


@pytest.fixture()
def connection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator:
    original = settings.database_url
    settings.database_url = TEST_DATABASE_URL
    monkeypatch.setattr(settings, "second_brain_staging_dir", tmp_path / "staging")
    for conn in get_connection():
        conn.execute(
            """
            TRUNCATE second_brain_staging, reference_crawl_recommendations, audit_events,
              document_references, parsed_documents, thesis_versions, submissions, users
            RESTART IDENTITY CASCADE
            """
        )
        yield conn
    settings.database_url = original


def _seed(conn, *, status: str = "candidate_found", pdf_url: str | None = "https://example.org/a.pdf") -> dict:
    ids = {key: str(uuid4()) for key in ("student", "supervisor", "submission", "version", "parsed", "reference")}
    for key, role in (("student", "student"), ("supervisor", "supervisor")):
        conn.execute(
            "INSERT INTO users (id, username, name, email, role, password_hash)"
            " VALUES (%s, %s, 'U', %s, %s, 'disabled')",
            (ids[key], f"u-{ids[key][:8]}", f"{ids[key][:8]}@example.com", role),
        )
    conn.execute(
        "INSERT INTO submissions (id, student_id, supervisor_id, title, status) VALUES (%s, %s, %s, 'T', 'uploaded')",
        (ids["submission"], ids["student"], ids["supervisor"]),
    )
    conn.execute(
        """
        INSERT INTO thesis_versions (id, submission_id, version_number, original_filename,
                                     file_path, upload_status, markdown_status)
        VALUES (%s, %s, 1, 'd.md', '/tmp/d.md', 'uploaded', 'pending')
        """,
        (ids["version"], ids["submission"]),
    )
    conn.execute(
        """
        INSERT INTO parsed_documents (id, thesis_version_id, parser_name, parser_version, source_format,
                                      status, extracted_text, paragraph_count, citation_count, reference_count)
        VALUES (%s, %s, 'p', '1', 'md', 'parsed', 'x', 1, 1, 1)
        """,
        (ids["parsed"], ids["version"]),
    )
    conn.execute(
        """
        INSERT INTO document_references (id, parsed_document_id, thesis_version_id, raw_text, title,
                                         authors_text, publication_year, bibliography_index, extraction_confidence)
        VALUES (%s, %s, %s, 'Pan, W. (2021). Doctoral employment.', 'Doctoral employment', 'Pan', 2021, 1, 0.9)
        """,
        (ids["reference"], ids["parsed"], ids["version"]),
    )
    evidence = {"candidate_full_text_url": pdf_url, "candidate_license": "cc-by"}
    conn.execute(
        """
        INSERT INTO reference_crawl_recommendations (id, submission_id, reference_id, source_db,
          candidate_title, candidate_doi, status, evidence_json)
        VALUES (%s, %s, %s, 'Crossref', 'Doctoral employment', '10.1080/X.1', %s, %s::jsonb)
        """,
        (str(uuid4()), ids["submission"], ids["reference"], status, json.dumps(evidence)),
    )
    return ids


def _stage(conn, ids: dict) -> dict:
    return asyncio.run(
        stage_reference_paper(
            conn, submission_id=ids["submission"], reference_id=ids["reference"], actor_user_id=ids["supervisor"]
        )
    )


def test_stages_pdf_manifest_row_and_audit_once_per_doi(connection, monkeypatch) -> None:
    calls = []

    async def fake_download(url: str) -> bytes:
        calls.append(url)
        return PDF

    monkeypatch.setattr(staging, "_download_pdf", fake_download)
    ids = _seed(connection)
    first = _stage(connection, ids)
    again = _stage(connection, ids)

    assert first["id"] == again["id"]
    assert calls == ["https://example.org/a.pdf"]  # the second request reuses the staged copy
    staged_dir = Path(settings.second_brain_staging_dir)
    assert (staged_dir / f"{first['id']}.pdf").read_bytes() == PDF
    manifest = json.loads((staged_dir / f"{first['id']}.json").read_text())
    assert manifest["doi"] == "10.1080/x.1"
    assert manifest["approved_by_user_id"] == ids["supervisor"]
    assert manifest["license"] == "cc-by"
    audit = connection.execute(
        "SELECT count(*) AS n FROM audit_events WHERE action = 'paper_staged_for_second_brain'"
    ).fetchone()
    assert audit["n"] == 1


def test_unmatched_reference_cannot_be_staged(connection) -> None:
    ids = _seed(connection, status="no_candidate_found")
    with pytest.raises(StagingError):
        _stage(connection, ids)


def test_paywalled_candidate_without_open_copy_is_refused(connection) -> None:
    ids = _seed(connection, pdf_url=None)
    with pytest.raises(StagingError, match="library"):
        _stage(connection, ids)
    assert connection.execute("SELECT count(*) AS n FROM second_brain_staging").fetchone()["n"] == 0


def test_html_landing_page_is_not_accepted_as_a_pdf(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200

        async def aiter_bytes(self):
            yield b"<!doctype html><title>Sign in</title>"

    class FakeStream:
        async def __aenter__(self):
            return FakeResponse()

        async def __aexit__(self, *_):
            return False

    class FakeClient:
        def __init__(self, *_, **__):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return False

        def stream(self, *_args, **_kwargs):
            return FakeStream()

    monkeypatch.setattr(staging.httpx, "AsyncClient", FakeClient)
    with pytest.raises(StagingError, match="not a PDF"):
        asyncio.run(staging._download_pdf("https://example.org/landing"))


def test_vault_result_files_update_status_and_failed_stays_staged(connection, monkeypatch) -> None:
    from app.services.second_brain.staging import sync_import_results

    async def fake_download(url: str) -> bytes:
        return PDF

    monkeypatch.setattr(staging, "_download_pdf", fake_download)
    ids = _seed(connection)
    staged = _stage(connection, ids)
    result_path = Path(settings.second_brain_staging_dir) / f"{staged['id']}.result.json"

    result_path.write_text(json.dumps({"status": "failed", "reason": "Docling missing"}))
    assert sync_import_results(connection) == 1
    row = connection.execute("SELECT status, import_result_json FROM second_brain_staging").fetchone()
    assert row["status"] == "staged"
    assert row["import_result_json"]["reason"] == "Docling missing"
    assert sync_import_results(connection) == 0  # unchanged file, no rewrite

    result_path.write_text(json.dumps({"status": "imported", "reason": "Converted and ingested"}))
    assert sync_import_results(connection) == 1
    assert connection.execute("SELECT status FROM second_brain_staging").fetchone()["status"] == "imported"
    audit = connection.execute(
        "SELECT count(*) AS n FROM audit_events WHERE action = 'paper_imported_by_vault'"
    ).fetchone()
    assert audit["n"] == 1


def test_manifest_carries_the_candidate_year(connection, monkeypatch) -> None:
    async def fake_download(url: str) -> bytes:
        return PDF

    monkeypatch.setattr(staging, "_download_pdf", fake_download)
    ids = _seed(connection)
    connection.execute("UPDATE reference_crawl_recommendations SET candidate_year = 2021")
    staged = _stage(connection, ids)
    manifest = json.loads((Path(settings.second_brain_staging_dir) / f"{staged['id']}.json").read_text())
    assert manifest["year"] == 2021


def test_manual_upload_is_staged_once_with_uploader_as_reviewer(connection) -> None:
    ids = _seed(connection)

    def upload(**overrides):
        args = {"content": PDF, "filename": "paper.pdf", "title": "  A hand-picked   paper ",
                "doi": None, "year": 2020, "actor_user_id": ids["supervisor"], **overrides}
        return asyncio.run(staging.stage_uploaded_pdf(connection, **args))

    first = upload()
    again = upload(title="Different title, same file")
    assert first["id"] == again["id"]
    row = connection.execute(
        "SELECT title, source_kind, review_kind, submission_id, doi FROM second_brain_staging"
    ).fetchone()
    assert row == {"title": "A hand-picked paper", "source_kind": "manual_upload",
                   "review_kind": "human_upload", "submission_id": None, "doi": None}
    with pytest.raises(StagingError, match="not a PDF"):
        upload(content=b"<html>")
    with pytest.raises(StagingError, match="title"):
        upload(content=PDF + b"x", title="  ")


def test_ledger_merges_staged_rows_with_pre_existing_vault_notes(connection, monkeypatch, tmp_path) -> None:
    from app.services.second_brain import ledger
    from app.services.second_brain.vault import VaultPaper

    ids = _seed(connection)
    staged = asyncio.run(staging.stage_uploaded_pdf(
        connection, content=PDF, filename="p.pdf", title="Uploaded", doi="10.1/up",
        year=2021, actor_user_id=ids["supervisor"],
    ))
    def note(note_id, doi):
        return VaultPaper(note_id=note_id, note_path=tmp_path / "vault/wiki/Papers" / f"{note_id}.md",
                          title=note_id, authors=(), year=2019, doi=doi, citation_key=None,
                          review_status="needs-review", evidence_strength="unknown", source_md_path=None)

    monkeypatch.setattr(ledger, "vault_root", lambda: tmp_path)
    monkeypatch.setattr(ledger, "load_papers", lambda: (note("Uploaded", "10.1/up"), note("Old", None)))
    result = ledger.build_ledger(connection)

    by_key = {item.key: item for item in result.items}
    uploaded = by_key[f"staging:{staged['id']}"]
    assert (uploaded.source, uploaded.review, uploaded.vault_note) == ("manual_upload", "human_upload", "Uploaded")
    old = by_key["vault:Old"]
    assert (old.source, old.review, old.status) == ("pre_existing", "not_recorded", "in_vault")
    assert "vault:Uploaded" not in by_key  # matched to its staging row, not listed twice
    assert result.summary.by_source == {"manual_upload": 1, "pre_existing": 1}
