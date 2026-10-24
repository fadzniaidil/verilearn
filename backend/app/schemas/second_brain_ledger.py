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
    source: Literal["crawl", "manual_upload", "pre_existing"]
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
