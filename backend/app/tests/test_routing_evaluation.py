"""Safety properties of the offline routing evaluation."""

import pytest

from app.services.scoring.evaluation import EvaluationCase, evaluate_cases


def _case(case_id: str, score: int, confidence: float, flags: list[str], outcome: str | None) -> EvaluationCase:
    return EvaluationCase.from_record({
        "case_id": case_id,
        "total_score": score,
        "confidence": confidence,
        "uncertainty_flags": flags,
        "human_outcome": outcome,
    })


def test_threshold_report_separates_disagreement_from_unjudged() -> None:
    report = evaluate_cases([
        _case("safe", 18, 0.91, [], "approve"),
        _case("missed", 18, 0.91, [], "revision_required"),
        _case("unknown", 18, 0.91, [], None),
        _case("uncertain", 18, 0.99, ["weak_crossref_match"], "approve"),
        _case("high-risk", 8, 0.99, [], "reject"),
    ], [0.82, 0.95])

    assert report["human_labelled"] == 4
    assert report["unjudged"] == 1
    assert report["thresholds"][0] == {
        "threshold": 0.82,
        "auto_approved": 3,
        "review_required": 2,
        "auto_approved_with_human_label": 2,
        "auto_approval_disagreements": 1,
        "disagreement_rate": 0.5,
    }
    assert report["thresholds"][1]["auto_approved"] == 0
    assert report["thresholds"][1]["disagreement_rate"] is None


def test_rejects_personal_fields_and_duplicate_ids() -> None:
    with pytest.raises(ValueError, match="student data"):
        EvaluationCase.from_record({"case_id": "one", "student_name": "Example"})
    case = _case("one", 10, 0.5, [], None)
    with pytest.raises(ValueError, match="unique"):
        evaluate_cases([case, case], [0.82])


@pytest.mark.parametrize("field,value", [
    ("total_score", 21),
    ("total_score", True),
    ("confidence", 1.1),
    ("uncertainty_flags", "weak_crossref_match"),
    ("human_outcome", "unknown"),
])
def test_rejects_invalid_cases(field: str, value: object) -> None:
    record = {"case_id": "case-1", "total_score": 15, "confidence": 0.8,
              "uncertainty_flags": [], "human_outcome": None}
    record[field] = value
    with pytest.raises(ValueError):
        EvaluationCase.from_record(record)
