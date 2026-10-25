from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LedgerPaper(BaseModel):
    """One paper in the Second Brain provenance ledger.

    `source` is how it arrived: an AI-crawl candidate a supervisor approved, a
    PDF uploaded by hand, or a paper that was in the vault before VERILEARN
    recorded anything (`pre_existing`, whose history is honestly unknown).
    """

    key: str
    title: str
    doi: str | None = None
    year: int | None = None
    source: Literal["crawl", "ai_crawl", "manual_upload", "pre_existing"]
    review: Literal["human_approval", "human_upload", "not_recorded"]
    reviewer_name: str | None = None
    status: Literal["staged", "import_failed", "imported", "rejected", "in_vault"]
    status_reason: str | None = None
    added_at: datetime | None = None
    imported_at: str | None = None
    license: str | None = None
    source_url: str | None = None
    original_filename: str | None = None
    submission_id: str | None = None
    submission_title: str | None = None
    staging_id: str | None = None
    vault_note: str | None = None
    vault_review_status: str | None = None
    # Advisory AI second opinion on a staged PDF; None for pre-existing papers.
    ai_check_status: Literal["pending", "consistent", "uncertain", "mismatch", "unavailable"] | None = None
    ai_check: dict | None = None


class LedgerSummary(BaseModel):
    vault_attached: bool
    in_vault: int
    staged: int
    needs_attention: int
    by_source: dict[str, int] = Field(default_factory=dict)


class SecondBrainLedger(BaseModel):
    summary: LedgerSummary
    items: list[LedgerPaper]


class VaultRunRequest(BaseModel):
    command: Literal["import-staged", "audit", "validate", "sync"]


class VaultRun(BaseModel):
    """One run of the vault's own CLI, started from VERILEARN."""

    id: str
    command: str
    status: Literal["queued", "running", "succeeded", "failed"]
    exit_code: int | None = None
    output_tail: str | None = None
    summary_json: dict = Field(default_factory=dict)
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    requested_by_name: str | None = None


class VaultRunList(BaseModel):
    items: list[VaultRun]


class PaperCrawlRequest(BaseModel):
    """Start an AI-guided search for papers on a topic (topic-only seeding)."""

    topic: str = Field(min_length=3, max_length=500)
    keywords: list[str] = Field(default_factory=list, max_length=10)
    year_from: int | None = Field(default=None, ge=1800, le=2100)
    year_to: int | None = Field(default=None, ge=1800, le=2100)


class PaperCrawlCandidate(BaseModel):
    """One search result with the AI's ranking. A ranking, never a decision."""

    id: str
    doi: str | None = None
    title: str
    authors: list[str] = Field(default_factory=list, validation_alias="authors_json")
    year: int | None = None
    venue: str | None = None
    abstract: str | None = None
    source_db: str | None = None
    landing_page_url: str | None = None
    oa_pdf_url: str | None = None
    license: str | None = None
    oa_status: str | None = None
    copy_kind: str | None = None
    copy_label: str | None = None
    ai_relevance: Literal["high", "medium", "low", "off_topic"] | None = None
    ai_confidence: float | None = None
    ai_reason: str | None = None
    paper_type: str | None = None
    decision: Literal["pending", "approved", "rejected", "staged", "skipped_no_oa", "failed"]
    staging_id: str | None = None
    error: str | None = None


class PaperCrawlJob(BaseModel):
    id: str
    topic: str
    params_json: dict = Field(default_factory=dict)
    status: Literal["queued", "searching", "screening", "ready", "staging", "failed"]
    query_plan_json: dict | None = None
    screening_status: str | None = None
    ai_provider: str | None = None
    ai_model: str | None = None
    candidate_count: int = 0
    error: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_by_name: str | None = None


class PaperCrawlJobDetail(PaperCrawlJob):
    candidates: list[PaperCrawlCandidate] = Field(default_factory=list)


class PaperCrawlJobList(BaseModel):
    items: list[PaperCrawlJob]


class PaperCrawlDecisionRequest(BaseModel):
    """Approve or reject shortlisted papers. Only approved papers with a legal copy are fetched."""

    approve: list[str] = Field(default_factory=list, max_length=100)
    reject: list[str] = Field(default_factory=list, max_length=100)


class PaperCrawlDecisionResult(BaseModel):
    approved: int
    rejected: int
    skipped_no_oa: int
    job: PaperCrawlJobDetail
