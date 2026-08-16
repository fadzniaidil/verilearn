from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.analysis import ParsedDocumentDetail
from app.schemas.email import rewrite_demo_email
from app.schemas.scoring import RiskAssessmentDetail, RubricScoreDetail
from app.schemas.claims import ClaimAnalysisRunDetail


class ReviewQueueSummary(BaseModel):
    id: str
    submission_id: str
    title: str
    student_name: str
    supervisor_name: str | None
    status: str
    priority: str
    risk_level: str
    confidence: float
    total_score: int
    reason: str
    created_at: datetime
    updated_at: datetime


class ReviewQueueList(BaseModel):
    items: list[ReviewQueueSummary]


class ExpertDecisionDetail(BaseModel):
    id: str
    review_queue_item_id: str
    submission_id: str
    risk_assessment_id: str
    supervisor_id: str | None
    decision_type: str
    comments: str
    overrides_routing: bool
    created_at: datetime


class ReviewQueueDetail(BaseModel):
    item: ReviewQueueSummary
    parsed_document: ParsedDocumentDetail
    rubric_score: RubricScoreDetail
    risk_assessment: RiskAssessmentDetail
    decisions: list[ExpertDecisionDetail]
    claim_analysis: ClaimAnalysisRunDetail | None = None


class ExpertDecisionCreate(BaseModel):
    decision_type: Literal["approve", "reject", "revision_required"]
    comments: str | None = Field(default=None, max_length=4000)
    supervisor_name: str | None = Field(default=None, max_length=160)
    supervisor_email: EmailStr | None = None

    @field_validator("supervisor_email", mode="before")
    @classmethod
    def rewrite_reserved_demo_domains(cls, value: object) -> object:
        return rewrite_demo_email(value)

    @model_validator(mode="after")
    def require_comments_for_flagged_decisions(self) -> "ExpertDecisionCreate":
        if self.comments is not None:
            self.comments = self.comments.strip() or None
        if self.decision_type in {"reject", "revision_required"} and not self.comments:
            raise ValueError("Comments are required for rejection or revision required decisions.")
        return self
