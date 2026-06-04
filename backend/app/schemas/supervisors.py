from datetime import datetime

from pydantic import BaseModel


class CountMetric(BaseModel):
    label: str
    count: int


class ConfidenceOutcomeMetric(BaseModel):
    decision_type: str
    count: int
    average_confidence: float


class CommonIssueMetric(BaseModel):
    issue: str
    count: int


class ExpertFeedbackDatum(BaseModel):
    submission_id: str
    risk_level: str
    confidence: float
    routing_decision: str
    decision_type: str
    overrides_routing: bool
    decided_at: datetime


class SupervisorDashboard(BaseModel):
    supervisor_id: str
    assigned_submission_count: int
    pending_review_count: int
    in_review_count: int
    completed_decision_count: int
    auto_approved_count: int
    risk_trends: list[CountMetric]
    decision_outcomes: list[CountMetric]
    confidence_by_decision: list[ConfidenceOutcomeMetric]
    common_issues: list[CommonIssueMetric]
    expert_feedback_dataset: list[ExpertFeedbackDatum]
