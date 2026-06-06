from datetime import datetime

from pydantic import BaseModel, Field


class CrawlerReferenceInput(BaseModel):
    raw_text: str
    title: str | None = None
    authors_text: str | None = None
    doi: str | None = None
    publication_year: int | None = None
    venue: str | None = None


class CrawlerJobCreate(BaseModel):
    references: list[CrawlerReferenceInput] = Field(min_length=1)
    sources: list[str] = Field(
        default_factory=lambda: [
            "crossref",
            "doi",
            "scopus",
            "ieee_xplore",
            "acm_digital_library",
            "google_scholar",
        ]
    )
    download_pdfs: bool = False
    trigger_source: str = "manual"
    requested_by_user_id: str | None = None


class CrawlerArtifactDetail(BaseModel):
    id: str
    item_id: str
    source: str
    url: str
    file_path: str | None
    content_type: str | None
    download_status: str
    download_error: str | None
    markdown_path: str | None
    markdown_status: str
    markdown_error: str | None
    created_at: datetime


class CrawlerSourceResultDetail(BaseModel):
    id: str
    item_id: str
    source: str
    status: str
    request_url: str | None
    status_code: int | None
    exists_in_source: bool
    metadata_json: dict
    similarity_json: dict
    error_message: str | None
    created_at: datetime


class CrawlerItemDetail(BaseModel):
    id: str
    job_id: str
    raw_text: str
    title: str | None
    authors_text: str | None
    doi: str | None
    publication_year: int | None
    venue: str | None
    status: str
    existence_status: str
    confidence: float
    indexed_sources_json: list[str]
    similarity_json: dict
    input_reference_json: dict
    review_status: str
    created_at: datetime
    source_results: list[CrawlerSourceResultDetail]
    artifacts: list[CrawlerArtifactDetail]


class CrawlerJobDetail(BaseModel):
    id: str
    requested_by_user_id: str | None
    trigger_source: str
    status: str
    requested_sources_json: list[str]
    request_json: dict
    download_pdfs: bool
    started_at: datetime
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    items: list[CrawlerItemDetail]


class CrawlerItemList(BaseModel):
    items: list[CrawlerItemDetail]
