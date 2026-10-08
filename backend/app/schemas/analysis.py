from datetime import datetime

from pydantic import BaseModel, Field


class CitationDetail(BaseModel):
    id: str
    raw_text: str
    normalized_text: str
    context_text: str
    paragraph_index: int
    character_start: int | None
    character_end: int | None
    extraction_confidence: float
    uncertainty_flags: list[str]


class ReferenceDetail(BaseModel):
    id: str
    raw_text: str
    title: str | None
    authors_text: str | None
    publication_year: int | None
    doi: str | None
    bibliography_index: int
    extraction_confidence: float
    uncertainty_flags: list[str]
    # Two independent opinions, kept apart on purpose. `latest_verification` is
    # always the Crossref record; `plausibility_assessment` is the AI's separate
    # judgement on whether the work looks real. Collapsing them into one field
    # would let the newer row hide the other's evidence.
    latest_verification: "ReferenceVerificationDetail | None" = None
    plausibility_assessment: "ReferenceVerificationDetail | None" = None


class ReferenceVerificationDetail(BaseModel):
    id: str
    reference_id: str
    source: str
    status: str
    matched_doi: str | None
    matched_title: str | None
    matched_authors_text: str | None
    matched_publication_year: int | None
    matched_venue: str | None
    confidence: float
    match_explanation: str
    uncertainty_flags: list[str]
    evidence_json: dict = Field(default_factory=dict)
    created_at: datetime


class ReferenceVerificationBatch(BaseModel):
    submission_id: str
    parsed_document_id: str
    verifications: list[ReferenceVerificationDetail]


class ParsedDocumentDetail(BaseModel):
    id: str
    thesis_version_id: str
    parser_name: str
    parser_version: str
    source_format: str
    status: str
    paragraph_count: int
    citation_count: int
    reference_count: int
    uncertainty_flags: list[str]
    created_at: datetime
    citations: list[CitationDetail]
    references: list[ReferenceDetail]


class SubmissionAnalysis(BaseModel):
    submission_id: str
    current_version_id: str | None
    analyses: list[ParsedDocumentDetail]
