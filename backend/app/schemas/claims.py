from datetime import datetime

from pydantic import BaseModel, Field


class ClaimEvidenceDetail(BaseModel):
    id: str
    claim_id: str
    citation_id: str | None
    reference_id: str | None
    alignment_score: float
    support_status: str
    factuality_status: str
    verification_status: str | None
    verification_confidence: float | None
    explanation: str
    evidence_json: dict = Field(default_factory=dict)
    uncertainty_flags: list[str]
    created_at: datetime


class ClaimDetail(BaseModel):
    id: str
    claim_text: str
    paragraph_index: int
    sentence_index: int
    claim_type: str
    extraction_confidence: float
    logical_consistency_status: str
    argument_strength: float
    uncertainty_flags: list[str]
    created_at: datetime
    evidence: list[ClaimEvidenceDetail]


class ClaimAnalysisRunDetail(BaseModel):
    id: str
    parsed_document_id: str
    thesis_version_id: str
    analyzer_name: str
    analyzer_version: str
    status: str
    claim_count: int
    supported_count: int
    review_required_count: int
    uncertainty_flags: list[str]
    created_at: datetime
    claims: list[ClaimDetail]


class SubmissionClaimAnalysis(BaseModel):
    submission_id: str
    analyses: list[ClaimAnalysisRunDetail]
