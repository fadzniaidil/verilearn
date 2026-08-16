from datetime import datetime

from pydantic import BaseModel


class ResearchLibraryCandidate(BaseModel):
    id: str
    doi: str | None
    title: str
    authors: list[str]
    journal_conference: str | None
    publication_year: int | None
    source_db: str
    oa_status: str | None
    license: str | None
    downloaded_at: datetime | None
    already_ingested: bool


class ResearchLibraryCandidateList(BaseModel):
    items: list[ResearchLibraryCandidate]


class ResearchLibraryPaper(BaseModel):
    id: str
    normalized_doi: str | None
    title: str
    authors: list[str]
    journal_conference: str | None
    publication_year: int | None
    source_dbs: list[str]
    oa_status: str | None
    license: str | None
    landing_page_url: str | None
    pdf_url: str | None
    ingestion_status: str
    review_status: str
    ingested_by_user_id: str
    linked_reference_count: int
    source_count: int
    created_at: datetime
    updated_at: datetime
    latest_content: "ResearchLibraryContentVersion | None" = None


class ResearchLibraryContentVersion(BaseModel):
    id: str
    research_library_paper_id: str
    version_number: int
    source_sha256: str | None
    source_size_bytes: int | None
    extraction_status: str
    parser_engine: str | None
    parser_warnings: list[str]
    extraction_error: str | None
    created_by_user_id: str
    created_at: datetime


class ResearchLibraryIngestRequest(BaseModel):
    crawler_paper_id: str


class ResearchLibraryPaperList(BaseModel):
    items: list[ResearchLibraryPaper]


class ResearchLibraryCataloguePaper(BaseModel):
    id: str
    normalized_doi: str | None
    title: str
    authors: list[str]
    journal_conference: str | None
    publication_year: int | None
    source_dbs: list[str]
    oa_status: str | None
    license: str | None
    ingestion_status: str
    review_status: str
    linked_reference_count: int
    source_count: int
    content_status: str
    content_version: int | None
    parser_engine: str | None
    created_at: datetime


class ResearchLibraryCatalogue(BaseModel):
    items: list[ResearchLibraryCataloguePaper]


class MarkdownPaperSummary(BaseModel):
    id: str
    title: str
    relative_path: str
    collection: str
    year: int | None
    excerpt: str
    size_bytes: int
    modified_at: datetime


class MarkdownPaperList(BaseModel):
    items: list[MarkdownPaperSummary]
