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


class ReferenceVerdictTotals(BaseModel):
    """How much of the automated reference checking a human has actually confirmed.

    `unjudged` is reported alongside the verdicts and is never folded into them.
    A reference nobody judged is not a reference the supervisor agreed with, and
    an accuracy figure that quietly assumed otherwise would be the exact false
    confidence this framework exists to prevent.
    """

    judged: int
    unjudged: int
    agree: int
    disagree: int
    unsure: int
    # None when no reference has been judged either way. A rate over an empty or
    # tiny denominator is not a measurement, so the counts above are the figures
    # to show; this is a convenience, not the headline.
    agreement_rate: float | None


class ReferenceCheckAccuracy(BaseModel):
    """Agreement broken down by what the automated check actually said.

    This is where detection quality becomes visible: how often a
    `likely_fabricated` flag was accepted is the framework's precision on the
    thing it exists to catch, and how often a `verified` or `likely_genuine`
    result was overturned is its false-negative signal.
    """

    assessed_source: str | None
    assessed_status: str | None
    judged: int
    agree: int
    disagree: int
    unsure: int
    agreement_rate: float | None


class RoutingCalibrationBand(BaseModel):
    """Whether the confidence attached to a routing decision means anything.

    `overridden` counts decisions where routing asked for human review and the
    supervisor approved anyway. If high-confidence cases are overturned as often
    as low-confidence ones, the number on the reviewer's screen is decoration.
    """

    band: str
    decisions: int
    overridden: int
    override_rate: float | None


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
    reference_verdict_totals: ReferenceVerdictTotals
    reference_check_accuracy: list[ReferenceCheckAccuracy]
    routing_calibration: list[RoutingCalibrationBand]
    expert_feedback_dataset: list[ExpertFeedbackDatum]
