# Routing evaluation baseline — 2026-10-25

## Changed files

- `backend/app/services/scoring/evaluation.py`: offline evaluation of candidate confidence thresholds on de-identified cases with explicit human outcomes and unjudged counts.
- `backend/app/scripts/evaluate_routing.py`: JSONL command-line entry point; no database access or settings mutation.
- `backend/app/tests/test_routing_evaluation.py`: checks disagreement counts, unjudged handling, input validation, and duplicate case rejection.
- `docs/evaluation-roadmap.md`: phased improvement plan and data collection requirements.
- `ARCHITECTURE.md`: records the new evaluation module.
- `MEMORY.md`: records the stable rule that threshold changes need representative independent labels, including auto-approved cases.

## Verification

- `cd backend && uv run pytest app/tests/test_routing_evaluation.py app/tests/test_scoring_routing.py -q`: 45 passed.
- Ran the CLI against two explicitly synthetic records through `.venv/bin/python`; it produced the expected threshold comparison.

## Notes

- No confidence threshold or approval rule was changed. A representative labelled dataset, including independently reviewed auto-approved cases, is still needed before interpreting threshold comparisons as real-world accuracy.
