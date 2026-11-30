from datetime import datetime

from pydantic import BaseModel, Field


class EvidenceWorkspaceReference(BaseModel):
    id: str
    title: str | None
    authors_text: str | None
    publication_year: int | None
    doi: str | None
    raw_text: str
    verification_status: str | None
    verification_confidence: float | None
    matched_venue: str | None
    uncertainty_flags: list[str] = Field(default_factory=list)
    # The fabrication check, reported beside the Crossref outcome rather than in
    # place of it. A source Crossref cannot confirm is not thereby fabricated,
    # and a supervisor needs both answers to tell those two cases apart.
    plausibility_status: str | None = None
    linked_claim_count: int


class EvidenceWorkspaceClaim(BaseModel):
    id: str
    claim_text: str
    paragraph_index: int
    claim_type: str
    extraction_confidence: float
    logical_consistency_status: str
    argument_strength: float
    support_status: str
    factuality_status: str
    alignment_score: float
    explanation: str
    citation_id: str | None
    citation_text: str | None
    reference_id: str | None
    uncertainty_flags: list[str] = Field(default_factory=list)
    requires_human_review: bool


class EvidenceWorkspace(BaseModel):
    submission_id: str
    thesis_version_id: str
    parsed_document_id: str
    parser_uncertainty_flags: list[str] = Field(default_factory=list)
    claim_analysis_run_id: str | None
    title: str
    student_id: str
    student_name: str
    supervisor_id: str
    generated_at: datetime
    claim_count: int
    reference_count: int
    review_required_count: int
    claims: list[EvidenceWorkspaceClaim]
    references: list[EvidenceWorkspaceReference]

