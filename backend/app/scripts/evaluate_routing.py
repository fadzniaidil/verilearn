"""Run a de-identified JSONL routing evaluation without database access.

Usage: uv run python -m app.scripts.evaluate_routing cases.jsonl --thresholds 0.72 0.82 0.9
"""

import argparse
import json
from pathlib import Path

from app.services.scoring.evaluation import EvaluationCase, evaluate_cases


def load_cases(path: Path) -> list[EvaluationCase]:
    cases = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            cases.append(EvaluationCase.from_record(json.loads(line)))
        except (ValueError, TypeError) as error:
            raise ValueError(f"Line {line_number}: {error}") from error
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path, help="JSONL file with pseudonymous, independently judged cases")
    parser.add_argument("--thresholds", nargs="+", type=float, default=[0.72, 0.82, 0.9])
    args = parser.parse_args()
    print(json.dumps(evaluate_cases(load_cases(args.cases), args.thresholds), indent=2))


if __name__ == "__main__":
    main()
