"""AI metadata check: advisory, stored per staged paper, never a silent pass."""

import asyncio
import json

import pytest

from app.services.second_brain import ai_check, staging
from app.services.second_brain.ai_check import check_staged_paper
from app.tests.test_second_brain_staging import PDF, _seed, connection  # noqa: F401 - fixture reuse


class _Config:
    def __init__(self, ready: bool) -> None:
        self.is_ready = ready
        self.provider = "claude_cli"
        self.model = "test-model"


def _staged(conn) -> str:
    ids = _seed(conn)
    staged = asyncio.run(staging.stage_uploaded_pdf(
        conn, content=PDF, filename="p.pdf", title="Attention Is All You Need",
        doi="10.48550/arxiv.1706.03762", year=2017, actor_user_id=ids["supervisor"],
    ))
    assert staged["ai_check_status"] == "pending"
    return staged["id"]


def _status(conn, staging_id: str) -> dict:
    return conn.execute(
        "SELECT ai_check_status, ai_check_json, ai_checked_at FROM second_brain_staging WHERE id = %s",
        (staging_id,),
    ).fetchone()


def test_verdict_is_stored_with_reasons_and_audited(connection, monkeypatch) -> None:  # noqa: F811
    staging_id = _staged(connection)
    monkeypatch.setattr(ai_check, "load_runtime_ai_config", lambda conn: _Config(True))
    monkeypatch.setattr(ai_check, "extract_first_pages", lambda path: "Attention Is All You Need " * 20)
    seen = {}

    def fake_prompt(system, payload, **kwargs):
        seen.update(payload)
        return json.dumps({
            "verdict": "consistent", "title_found": True, "doi_found": True, "year_found": True,
            "identified_title": "Attention Is All You Need", "reasons": ["Title on page 1"], "confidence": 0.95,
        })

    monkeypatch.setattr(ai_check, "run_provider_prompt", fake_prompt)
    result = check_staged_paper(connection, staging_id)

    assert result["status"] == "consistent"
    row = _status(connection, staging_id)
    assert row["ai_check_status"] == "consistent"
    assert row["ai_check_json"]["reasons"] == ["Title on page 1"]
    assert row["ai_checked_at"] is not None
    # Only the claimed metadata and the PDF's first pages leave the app.
    assert set(seen) == {"prompt_version", "claimed", "first_pages_text"}
    audit = connection.execute(
        "SELECT count(*) AS n FROM audit_events WHERE action = 'ai_metadata_check'"
    ).fetchone()
    assert audit["n"] == 1


@pytest.mark.parametrize(
    ("ready", "text", "reason"),
    [(False, "x" * 500, "turned off"), (True, None, "No readable text")],
)
def test_check_that_cannot_run_is_unavailable_not_a_pass(connection, monkeypatch, ready, text, reason) -> None:  # noqa: F811
    staging_id = _staged(connection)
    monkeypatch.setattr(ai_check, "load_runtime_ai_config", lambda conn: _Config(ready))
    monkeypatch.setattr(ai_check, "extract_first_pages", lambda path: text)
    monkeypatch.setattr(ai_check, "run_provider_prompt", lambda *a, **k: pytest.fail("model must not be called"))
    check_staged_paper(connection, staging_id)
    row = _status(connection, staging_id)
    assert row["ai_check_status"] == "unavailable"
    assert reason in row["ai_check_json"]["reason"]


def test_malformed_model_output_is_unavailable(connection, monkeypatch) -> None:  # noqa: F811
    staging_id = _staged(connection)
    monkeypatch.setattr(ai_check, "load_runtime_ai_config", lambda conn: _Config(True))
    monkeypatch.setattr(ai_check, "extract_first_pages", lambda path: "text " * 100)
    monkeypatch.setattr(ai_check, "run_provider_prompt", lambda *a, **k: "Sure! Here is my answer.")
    check_staged_paper(connection, staging_id)
    assert _status(connection, staging_id)["ai_check_status"] == "unavailable"


def test_short_or_missing_text_layer_reads_as_none(tmp_path) -> None:
    assert ai_check.extract_first_pages(str(tmp_path / "missing.pdf")) is None
