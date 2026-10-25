"""AI paper crawl, phase 1: plan, search, screen, shortlist. Nothing is downloaded."""

import asyncio
import json
import os
from collections.abc import Iterator
from uuid import uuid4

import pytest

from app.core.config import settings
from app.db.connection import get_connection
from app.services.ai_settings import RuntimeAIConfig
from app.services.references.crawler_sources import _openalex_abstract
from app.services.second_brain.paper_crawl import jobs, planner, screener
from app.services.second_brain.paper_crawl.jobs import CrawlJobBusy, create_job, execute_job, get_job
from app.services.second_brain.paper_crawl.search import drop_excluded, merge_candidates, to_candidate_row

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://root@localhost:5432/verilearn_test")
READY = RuntimeAIConfig(provider="claude_cli", model="m", enabled=True)
DISABLED = RuntimeAIConfig(provider="claude_cli", model="m", enabled=False)


def _paper(title: str, doi: str = "", **extra) -> dict:
    return {"title": title, "doi": doi, "source_db": "OpenAlex", **extra}


# --- planner ---------------------------------------------------------------


def test_planner_falls_back_to_the_topic_when_ai_is_off(monkeypatch) -> None:
    monkeypatch.setattr(planner, "run_provider_prompt", lambda *a, **k: pytest.fail("model must not be called"))
    plan, status = planner.plan_queries("  retrieval augmented   generation ", [], DISABLED)
    assert status == "ai_disabled"
    assert [item.query for item in plan.queries] == ["retrieval augmented generation"]


def test_planner_degrades_on_a_malformed_answer(monkeypatch) -> None:
    monkeypatch.setattr(planner, "run_provider_prompt", lambda *a, **k: "Sure! Here are some queries.")
    plan, status = planner.plan_queries("graph neural networks", [], READY)
    assert status == "ai_failed"
    assert len(plan.queries) == 1


def test_planner_retries_once_after_a_truncated_answer(monkeypatch) -> None:
    good = json.dumps({"queries": [{"query": "citation hallucination detection", "purpose": "core"}]})
    answers = iter([good[:-1], good])
    monkeypatch.setattr(planner, "run_provider_prompt", lambda *a, **k: next(answers))
    plan, status = planner.plan_queries("hallucinated citations", [], READY)
    assert status == "ai" and plan.queries[0].query == "citation hallucination detection"


def test_planner_rejects_extra_fields_and_drops_duplicate_queries(monkeypatch) -> None:
    answer = {
        "queries": [
            {"query": "graph neural networks", "purpose": "core"},
            {"query": "Graph  Neural Networks", "purpose": "synonym"},
            {"query": "GNN survey", "purpose": "survey"},
        ]
    }
    monkeypatch.setattr(planner, "run_provider_prompt", lambda *a, **k: json.dumps(answer))
    plan, status = planner.plan_queries("graph neural networks", [], READY)
    assert status == "ai"
    assert [item.query for item in plan.queries] == ["graph neural networks", "GNN survey"]

    answer["queries"][0]["download"] = True
    monkeypatch.setattr(planner, "run_provider_prompt", lambda *a, **k: json.dumps(answer))
    assert planner.plan_queries("graph neural networks", [], READY)[1] == "ai_failed"


# --- screener --------------------------------------------------------------


def _screens(count: int, relevance: str = "high") -> str:
    return json.dumps(
        {
            "screens": [
                {"item_index": i, "relevance": relevance, "confidence": 0.8, "reason": "On topic.", "paper_type": "method"}
                for i in range(count)
            ]
        }
    )


def test_screener_only_sends_public_metadata(monkeypatch) -> None:
    sent = {}

    def fake(prompt, payload, **kwargs):
        sent.update(payload)
        return _screens(1)

    monkeypatch.setattr(screener, "run_provider_prompt", fake)
    candidate = {"title": "T", "abstract": "A" * 5000, "venue": "V", "year": 2024, "oa_pdf_url": "https://x/y.pdf"}
    results, status = screener.screen_candidates("topic", [candidate], READY)
    assert status == "ai" and results[0].relevance == "high"
    assert set(sent["items"][0]) == {"item_index", "title", "abstract", "venue", "year"}
    assert len(sent["items"][0]["abstract"]) == screener.ABSTRACT_CHARS


def test_screener_leaves_a_failed_batch_unranked(monkeypatch) -> None:
    calls = iter([_screens(screener.BATCH_SIZE), "not json"])
    monkeypatch.setattr(screener, "run_provider_prompt", lambda *a, **k: next(calls))
    candidates = [{"title": f"Paper {i}"} for i in range(screener.BATCH_SIZE + 3)]
    results, status = screener.screen_candidates("topic", candidates, READY)
    assert status == "ai_partial"
    assert all(result is not None for result in results[: screener.BATCH_SIZE])
    assert results[screener.BATCH_SIZE :] == [None, None, None]


def test_screener_refuses_missing_item_indexes(monkeypatch) -> None:
    monkeypatch.setattr(screener, "run_provider_prompt", lambda *a, **k: _screens(1))
    results, status = screener.screen_candidates("topic", [{"title": "a"}, {"title": "b"}], READY)
    assert status == "ai_failed" and results == [None, None]


# --- search ----------------------------------------------------------------


def test_merge_dedupes_by_doi_and_fills_missing_fields() -> None:
    openalex = [_paper("Attention Is All You Need", "10.5555/ABC", year=2017)]
    semantic = [_paper("Attention is all you need", "https://doi.org/10.5555/abc", abstract="Transformers.", year=2017)]
    merged = merge_candidates([openalex, semantic], year_from=None, year_to=None)
    assert len(merged) == 1
    assert merged[0]["abstract"] == "Transformers."


def test_merge_applies_the_year_range_and_skips_untitled_papers() -> None:
    papers = [_paper("Old paper about graphs", year=2001), _paper("New paper about graphs", year=2023), _paper("", year=2023)]
    merged = merge_candidates([papers], year_from=2020, year_to=None)
    assert [paper["title"] for paper in merged] == ["New paper about graphs"]


def test_a_doi_landing_page_is_not_a_downloadable_copy() -> None:
    row = to_candidate_row({**_paper("A paper title here", "10.1/x"), "dedupe_key": "doi:10.1/x", "pdf_url": "https://doi.org/10.1/x"})
    assert row["oa_pdf_url"] is None and row["copy_kind"] is None
    row = to_candidate_row({**_paper("A paper title here"), "dedupe_key": "k", "pdf_url": "https://arxiv.org/pdf/1.pdf"})
    assert row["copy_kind"] == "preprint"


def test_exclude_terms_drop_only_whole_word_title_matches() -> None:
    papers = [_paper("Transformer networks for power grid stability"), _paper("Transformers for citation checking"),
              _paper("Gridlock in peer review")]
    kept, dropped = drop_excluded(papers, ["power grid", "grid"])
    assert [paper["title"] for paper in kept] == ["Transformers for citation checking", "Gridlock in peer review"]
    assert dropped == 1
    assert drop_excluded(papers, []) == (papers, 0)


def test_planner_discards_unusable_exclude_terms(monkeypatch) -> None:
    answer = {"queries": [{"query": "graph neural networks", "purpose": "core"}], "exclude_terms": ["a", "chemistry", " "]}
    monkeypatch.setattr(planner, "run_provider_prompt", lambda *a, **k: json.dumps(answer))
    plan, _ = planner.plan_queries("graph neural networks", [], READY)
    assert plan.exclude_terms == ["chemistry"]


def test_openalex_abstract_is_rebuilt_in_word_order() -> None:
    assert _openalex_abstract({"world": [1], "hello": [0], "again": [2]}) == "hello world again"
    assert _openalex_abstract(None) is None


# --- jobs (database) -------------------------------------------------------


@pytest.fixture()
def connection() -> Iterator:
    original = settings.database_url
    settings.database_url = TEST_DATABASE_URL
    for conn in get_connection():
        conn.execute("TRUNCATE paper_crawl_jobs, second_brain_staging, audit_events, users RESTART IDENTITY CASCADE")
        conn.commit()
        yield conn
    settings.database_url = original


def _user(conn, role: str = "supervisor") -> str:
    user_id = str(uuid4())
    conn.execute(
        "INSERT INTO users (id, username, name, email, role, password_hash) VALUES (%s, %s, 'U', %s, %s, 'x')",
        (user_id, f"u-{user_id[:8]}", f"{user_id[:8]}@example.com", role),
    )
    return user_id


def test_one_running_search_per_person(connection) -> None:
    user = _user(connection)
    create_job(connection, topic="graph neural networks", keywords=[], year_from=None, year_to=None, user_id=user)
    with pytest.raises(CrawlJobBusy):
        create_job(connection, topic="something else", keywords=[], year_from=None, year_to=None, user_id=user)


def test_a_job_runs_to_a_ranked_shortlist_without_downloading(connection, monkeypatch) -> None:
    user = _user(connection)
    job = create_job(connection, topic="graph neural networks", keywords=[], year_from=None, year_to=None, user_id=user)
    connection.commit()

    async def fake_search(queries, *, year_from, year_to):
        return [
            to_candidate_row({**_paper("Off topic paper about cooking"), "dedupe_key": "title:cook"}),
            to_candidate_row({**_paper("A survey of graph neural networks", "10.1/gnn"), "dedupe_key": "doi:10.1/gnn",
                              "pdf_url": "https://arxiv.org/pdf/1.pdf"}),
        ]

    def fake_screen(topic, candidates, config, connection=None):
        relevance = ["off_topic", "high"]
        return [screener.CandidateScreen(item_index=i, relevance=relevance[i], confidence=0.9, reason="r", paper_type="survey")
                for i in range(len(candidates))], "ai"

    monkeypatch.setattr(jobs, "search_topic", fake_search)
    monkeypatch.setattr(jobs, "screen_candidates", fake_screen)
    monkeypatch.setattr(jobs, "load_runtime_ai_config", lambda conn: DISABLED)
    asyncio.run(execute_job(job["id"]))

    done = get_job(connection, job["id"])
    assert done["status"] == "ready" and done["candidate_count"] == 2
    assert done["query_plan_json"]["status"] == "ai_disabled"
    assert [c["title"] for c in done["candidates"]] == ["A survey of graph neural networks", "Off topic paper about cooking"]
    assert {c["decision"] for c in done["candidates"]} == {"pending"}


def test_a_crashed_job_is_marked_failed(connection, monkeypatch) -> None:
    user = _user(connection)
    job = create_job(connection, topic="graph neural networks", keywords=[], year_from=None, year_to=None, user_id=user)
    connection.commit()

    async def boom(*a, **k):
        raise RuntimeError("network down")

    monkeypatch.setattr(jobs, "search_topic", boom)
    monkeypatch.setattr(jobs, "load_runtime_ai_config", lambda conn: DISABLED)
    asyncio.run(execute_job(job["id"]))
    assert get_job(connection, job["id"])["status"] == "failed"


# --- phase 2: decisions and staging ----------------------------------------

from app.services.second_brain.paper_crawl import stage  # noqa: E402
from app.services.second_brain.paper_crawl.stage import (  # noqa: E402
    CrawlStageError,
    execute_staging,
    queue_staging,
    record_decisions,
)
from app.services.second_brain.staging import StagingError  # noqa: E402


@pytest.fixture()
def ready_job(connection, monkeypatch, tmp_path):
    """A ready job with an open-access paper, a paywalled one and an unreachable one."""
    monkeypatch.setattr(settings, "second_brain_staging_dir", tmp_path / "staging")
    user = _user(connection)
    job = create_job(connection, topic="graph neural networks", keywords=[], year_from=None, year_to=None, user_id=user)
    connection.commit()

    async def fake_search(queries, *, year_from, year_to):
        return [
            to_candidate_row({**_paper("Open paper on graph networks", "10.1/open"), "dedupe_key": "doi:10.1/open",
                              "pdf_url": "https://arxiv.org/pdf/1.pdf"}),
            to_candidate_row({**_paper("Paywalled paper on graph networks", "10.1/paid"), "dedupe_key": "doi:10.1/paid"}),
            to_candidate_row({**_paper("Broken link paper on graphs", "10.1/broken"), "dedupe_key": "doi:10.1/broken",
                              "pdf_url": "https://example.org/broken.pdf"}),
        ]

    monkeypatch.setattr(jobs, "search_topic", fake_search)
    monkeypatch.setattr(jobs, "load_runtime_ai_config", lambda conn: DISABLED)
    asyncio.run(execute_job(job["id"]))
    by_doi = {c["doi"]: c["id"] for c in get_job(connection, job["id"])["candidates"]}
    return {"job": job, "user": user, "ids": by_doi}


def test_a_paywalled_paper_cannot_be_approved(connection, ready_job) -> None:
    ids = ready_job["ids"]
    counts = record_decisions(
        connection, job_id=ready_job["job"]["id"], approve=[ids["10.1/open"], ids["10.1/paid"]], reject=[],
        user_id=ready_job["user"],
    )
    assert counts == {"approved": 1, "rejected": 0, "skipped_no_oa": 1}
    with pytest.raises(CrawlStageError):
        record_decisions(connection, job_id=ready_job["job"]["id"], approve=[ids["10.1/open"]],
                         reject=[ids["10.1/open"]], user_id=ready_job["user"])


def test_nothing_is_staged_without_an_approval(connection, ready_job) -> None:
    with pytest.raises(CrawlStageError):
        queue_staging(connection, job_id=ready_job["job"]["id"], user_id=ready_job["user"])


def test_approved_papers_are_staged_as_ai_crawl_and_failures_are_kept(connection, ready_job, monkeypatch) -> None:
    ids = ready_job["ids"]
    job_id = ready_job["job"]["id"]
    record_decisions(connection, job_id=job_id, approve=[ids["10.1/open"], ids["10.1/broken"]], reject=[],
                     user_id=ready_job["user"])
    assert queue_staging(connection, job_id=job_id, user_id=ready_job["user"]) == 2
    connection.commit()

    async def fake_download(url: str) -> bytes:
        if "broken" in url:
            raise StagingError("The link returned a web page, not a PDF. Open it and download manually.")
        return b"%PDF-1.4 fake paper"

    checked: list[str] = []
    monkeypatch.setattr(stage, "_download_pdf", fake_download)
    monkeypatch.setattr(stage, "check_in_background", checked.append)
    asyncio.run(execute_staging(job_id, ready_job["user"]))

    done = get_job(connection, job_id)
    assert done["status"] == "ready"
    decisions = {c["doi"]: c for c in done["candidates"]}
    assert decisions["10.1/open"]["decision"] == "staged"
    assert decisions["10.1/broken"]["decision"] == "failed" and "web page" in decisions["10.1/broken"]["error"]
    assert decisions["10.1/paid"]["decision"] == "pending"
    row = connection.execute(
        "SELECT source_kind, review_kind, crawl_candidate_id FROM second_brain_staging WHERE doi = '10.1/open'"
    ).fetchone()
    assert row == {"source_kind": "ai_crawl", "review_kind": "human_approval", "crawl_candidate_id": ids["10.1/open"]}
    assert checked == [decisions["10.1/open"]["staging_id"]]
    manifest = json.loads(next((settings.second_brain_staging_dir).glob("*.json")).read_text())
    assert manifest["topic"] == "graph neural networks" and manifest["crawl_job_id"] == job_id
