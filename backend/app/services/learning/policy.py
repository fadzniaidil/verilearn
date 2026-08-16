from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from psycopg import Connection

POLICY_VERSION = "priority-v1"
MINIMUM_DECISIONS = 3
ADVERSE_RATE_THRESHOLD = 2 / 3


@dataclass(frozen=True)
class LearningPriorityPolicy:
    policy_version: str
    decision_sample_count: int
    adverse_decision_count: int
    adverse_rate: float
    original_priority: str
    applied_priority: str
    evidence_cutoff: datetime | None
    explanation: str

    @property
    def changed(self) -> bool:
        return self.original_priority != self.applied_priority


def get_learning_evidence(connection: Connection, supervisor_id: str | None) -> dict:
    if supervisor_id is None:
        return {"sample_count": 0, "adverse_count": 0, "evidence_cutoff": None}
    row = connection.execute(
        """
        SELECT COUNT(*) AS sample_count,
          COUNT(*) FILTER (WHERE decision_type IN ('reject', 'revision_required')) AS adverse_count,
          MAX(created_at) AS evidence_cutoff
        FROM expert_decisions WHERE supervisor_id = %s
        """,
        (supervisor_id,),
    ).fetchone()
    return dict(row)


def evaluate_priority_policy(
    original_priority: str,
    evidence: dict,
    *,
    eligible_for_human_review: bool = True,
) -> LearningPriorityPolicy:
    sample_count = int(evidence.get("sample_count") or 0)
    adverse_count = int(evidence.get("adverse_count") or 0)
    adverse_rate = adverse_count / sample_count if sample_count else 0.0
    changed = (
        eligible_for_human_review
        and original_priority == "normal"
        and sample_count >= MINIMUM_DECISIONS
        and adverse_rate >= ADVERSE_RATE_THRESHOLD
    )
    applied_priority = "high" if changed else original_priority
    explanation = (
        "Review priority increased because prior expert outcomes met the conservative adverse-outcome threshold. Routing eligibility was unchanged."
        if changed
        else (
            "Learning policy was observed but not applied because this case was not routed for human review."
            if not eligible_for_human_review
            else "Historical expert outcomes did not change review priority. Routing eligibility was unchanged."
        )
    )
    return LearningPriorityPolicy(
        POLICY_VERSION, sample_count, adverse_count, round(adverse_rate, 4),
        original_priority, applied_priority, evidence.get("evidence_cutoff"), explanation,
    )


def record_policy_application(connection: Connection, *, risk_assessment_id: str, supervisor_id: str | None, policy: LearningPriorityPolicy) -> str:
    application_id = str(uuid4())
    connection.execute(
        """
        INSERT INTO learning_policy_applications (
          id, risk_assessment_id, supervisor_id, policy_version, decision_sample_count,
          adverse_decision_count, adverse_rate, original_priority, applied_priority,
          evidence_cutoff, explanation
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (application_id, risk_assessment_id, supervisor_id, policy.policy_version,
         policy.decision_sample_count, policy.adverse_decision_count, policy.adverse_rate,
         policy.original_priority, policy.applied_priority, policy.evidence_cutoff, policy.explanation),
    )
    return application_id
