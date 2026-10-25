"""Offline routing evaluation on explicitly adjudicated, de-identified cases.

This module does not query student data or alter routing. A reviewer supplies a
small JSONL export with the score, confidence, flags, and independent human
outcome for each case. Cases without that outcome remain visible as unjudged.
"""

from dataclasses import dataclass
from typing import Literal

from app.services.scoring.routing import _classify_risk


HumanOutcome = Literal["approve", "reject", "revision_required"]


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    total_score: int
    confidence: float
    uncertainty_flags: tuple[str, ...]
    human_outcome: HumanOutcome | None

    @classmethod
    def from_record(cls, record: dict) -> "EvaluationCase":
        allowed = {"case_id", "total_score", "confidence", "uncertainty_flags", "human_outcome"}
        extra = set(record) - allowed
        if extra:
            raise ValueError(f"Unexpected fields: {', '.join(sorted(extra))}. Do not include student data.")
        case_id = record.get("case_id")
        score = record.get("total_score")
        confidence = record.get("confidence")
        flags = record.get("uncertainty_flags", [])
        outcome = record.get("human_outcome")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("case_id must be a non-empty pseudonymous string")
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 20:
            raise ValueError(f"{case_id}: total_score must be an integer from 0 to 20")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ValueError(f"{case_id}: confidence must be between 0 and 1")
        if not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags):
            raise ValueError(f"{case_id}: uncertainty_flags must be a list of strings")
        if outcome not in (None, "approve", "reject", "revision_required"):
            raise ValueError(f"{case_id}: human_outcome is invalid")
        return cls(case_id.strip(), score, float(confidence), tuple(flags), outcome)


def evaluate_cases(cases: list[EvaluationCase], thresholds: list[float]) -> dict:
    """Count routing outcomes; never treat a missing expert label as approval."""
    if not cases:
        raise ValueError("At least one evaluation case is required")
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("case_id values must be unique")
    if not thresholds or any(not 0 <= threshold <= 1 for threshold in thresholds):
        raise ValueError("Thresholds must be between 0 and 1")

    rows = []
    for threshold in thresholds:
        auto_approved = 0
        auto_with_human_label = 0
        auto_disagreed = 0
        review_required = 0
        for case in cases:
            decision = _classify_risk(
                case.total_score,
                case.confidence,
                list(case.uncertainty_flags),
                high_confidence_threshold=threshold,
            )["routing_decision"]
            if decision == "auto_approved":
                auto_approved += 1
                if case.human_outcome is not None:
                    auto_with_human_label += 1
                    if case.human_outcome != "approve":
                        auto_disagreed += 1
            else:
                review_required += 1
        rows.append({
            "threshold": threshold,
            "auto_approved": auto_approved,
            "review_required": review_required,
            "auto_approved_with_human_label": auto_with_human_label,
            "auto_approval_disagreements": auto_disagreed,
            "disagreement_rate": round(auto_disagreed / auto_with_human_label, 3) if auto_with_human_label else None,
        })
    return {
        "cases": len(cases),
        "human_labelled": sum(case.human_outcome is not None for case in cases),
        "unjudged": sum(case.human_outcome is None for case in cases),
        "thresholds": rows,
        "limitation": "Reviewed cases are a selected sample; this does not establish safety of auto-approval on unseen drafts.",
    }
