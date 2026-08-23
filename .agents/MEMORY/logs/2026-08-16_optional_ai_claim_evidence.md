# Optional AI claim-evidence integration

## Changed files

- `backend/app/core/config.py`
- `backend/app/services/claims/ai_provider.py`
- `backend/app/services/claims/analysis.py`
- `backend/app/tests/test_claim_analysis.py`
- `backend/app/tests/test_claim_ai_provider.py`
- `ARCHITECTURE.md`
- `docs/project-plan.md`
- `MEMORY.md`

## What changed

Added an explicitly enabled OpenAI Responses API enhancement to the deterministic
claim-evidence analyzer. Requests contain only extracted claims and aligned citation/reference
metadata, use strict structured outputs and `store: false`, and are batched. Results retain
provider/model/prompt provenance. Provider errors preserve deterministic processing;
low-confidence or conflicting AI signals require supervisor review.

No route, request, or response shape changed. No migration was needed because provenance is
stored in the existing `claim_evidence_results.evidence_json` field.

## Verification

`uv run pytest app/tests/test_claim_analysis.py app/tests/test_claim_ai_provider.py app/tests/test_scoring_routing.py`

Result: 36 passed.

Full backend regression: `uv run pytest` — 89 passed, 1 skipped, with one existing
Starlette/httpx deprecation warning.

## Remaining risks and notes

- Production activation requires an API key and an explicit data-governance decision.
- AI evidence is currently limited to citation/reference metadata; full-text entailment remains deferred.
- Evaluate against supervisor-labelled cases before enabling it by default.
