from datetime import datetime

from pydantic import BaseModel


class FeedbackIssue(BaseModel):
    reference_id: str | None
    citation_or_reference: str
    issue: str
    evidence: str


class StudentFeedbackDetail(BaseModel):
    id: str
    student_id: str
    submission_id: str
    expert_decision_id: str | None
    risk_assessment_id: str | None
    decision_status: str
    summary: str
    issues: list[FeedbackIssue]
    revision_suggestions: list[str]
    created_at: datetime


class StudentFeedbackList(BaseModel):
    student_id: str
    feedback: list[StudentFeedbackDetail]
