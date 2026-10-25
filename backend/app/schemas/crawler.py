from datetime import datetime

from pydantic import BaseModel, Field


class CrawlerSearchRequest(BaseModel):
    query: str
    limit: int = Field(default=5, ge=1, le=50)
    full_text_only: bool = True
    platforms: list[str] = Field(
        default_factory=lambda: [
            "Crossref",
            "arXiv",
            "OpenAlex",
            "Scopus",
            "IEEE Xplorer",
            "Springer Nature",
            "Google Scholar",
        ]
    )


class CrawlerDownloadRequest(BaseModel):
    url: str
    title: str
    doi: str | None = None
    authors: list[str] = Field(default_factory=list)
    journal_conference: str | None = None
    year: int | None = None
    source_db: str = "Manual Download"
    quartile_index: str | None = None


class CrawlerPaperResult(BaseModel):
    source_db: str
    doi: str | None = None
    title: str
    authors: list[str]
    journal_conference: str | None = None
    year: int | None = None
    pdf_url: str | None = None
    quartile_index: str | None = None
    oa_status: str | None = None
    license: str | None = None
    landing_page_url: str | None = None
    evidence_json: dict = Field(default_factory=dict)


class CrawlerDoiResult(BaseModel):
    status: str
    doi: str | None = None
    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    journal: str | None = None
    year: int | None = None
    publisher: str | None = None
    abstract: str | None = None
    pdf_url: str | None = None
    source_db: str = "Crossref"
    message: str | None = None
    oa_status: str | None = None
    license: str | None = None
    landing_page_url: str | None = None
    evidence_json: dict = Field(default_factory=dict)


class CrawlerDownloadResult(BaseModel):
    status: str
    message: str | None = None
    filename: str | None = None
    filepath: str | None = None
    file_size_bytes: int | None = None
    url: str | None = None
    saved_to_database: bool = False
    oa_status: str | None = None
    license: str | None = None
    landing_page_url: str | None = None
    evidence_json: dict = Field(default_factory=dict)


class CrawlerStoredPaper(BaseModel):
    id: str
    doi: str | None
    title: str
    authors: list[str]
    journal_conference: str | None
    publication_year: int | None
    pdf_url: str | None
    file_path: str | None
    file_size_bytes: int | None
    source_db: str
    quartile_index: str | None
    oa_status: str | None
    license: str | None
    landing_page_url: str | None
    evidence_json: dict
    downloaded_at: datetime | None
    last_seen_at: datetime
