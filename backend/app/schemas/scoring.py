from datetime import datetime

from pydantic import BaseModel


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
