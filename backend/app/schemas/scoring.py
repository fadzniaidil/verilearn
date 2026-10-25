from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class RubricScoreDetail(BaseModel):
    id: str
    parsed_document_id: str
    thesis_version_id: str
    existence_score: int
    credibility_score: int
    relevance_score: int
    accuracy_score: int
    total_score: int
    explanation: dict[str, str]
    created_at: datetime
    # Supervisor corrections, newest first. The scores above always remain the
    # engine's own output: an override is recorded beside it, never over it.
    overrides: list["RubricScoreOverrideDetail"] = Field(default_factory=list)


class RubricScoreOverrideCreate(BaseModel):
    """A supervisor's correction to a rubric pre-score.

    The rubric prioritises and explains review work; it is never the final
    academic mark. This lets an expert say so on the record without the original
    engine score being altered - the gap between the two is what makes rubric
    weights improvable later.
    """

    existence_score: int = Field(ge=0, le=5)
    credibility_score: int = Field(ge=0, le=5)
    relevance_score: int = Field(ge=0, le=5)
    accuracy_score: int = Field(ge=0, le=5)
    # Required: a correction with no stated reason is not auditable, and this
    # record may be read in an appeal.
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def reject_blank_reason(cls, value: str) -> str:
        reason = value.strip()
        if not reason:
            raise ValueError("A reason is required when overriding a rubric score.")
        return reason

    @property
    def total_score(self) -> int:
        return (
            self.existence_score
            + self.credibility_score
            + self.relevance_score
            + self.accuracy_score
        )


class RubricScoreOverrideDetail(BaseModel):
    id: str
    rubric_score_id: str
    expert_decision_id: str | None
    supervisor_id: str | None
    existence_score: int
    credibility_score: int
    relevance_score: int
    accuracy_score: int
    total_score: int
    reason: str
    created_at: datetime


class RiskAssessmentDetail(BaseModel):
    id: str
    rubric_score_id: str
    parsed_document_id: str
    thesis_version_id: str
    risk_level: str
    confidence: float
    routing_decision: str
    priority: str
    explanation: str
    uncertainty_flags: list[str]
    # The confidence threshold in force when this assessment was routed. None on
    # rows written before provenance was recorded - not backfilled, because
    # inventing a threshold for a past decision would be worse than admitting it
    # is unknown.
    high_confidence_threshold: float | None = None
    created_at: datetime


class ReviewQueueItemDetail(BaseModel):
    id: str
    submission_id: str
    parsed_document_id: str
    risk_assessment_id: str
    status: str
    priority: str
    reason: str
    created_at: datetime
    updated_at: datetime


class ScoringResult(BaseModel):
    submission_id: str
    rubric_score: RubricScoreDetail
    risk_assessment: RiskAssessmentDetail
    review_queue_item: ReviewQueueItemDetail | None


RubricScoreDetail.model_rebuild()
