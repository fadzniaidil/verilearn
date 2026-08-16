# AI Detection and Analysis Layer 2.1/2.2 MVP

## Changed files

- Added migration `019_claim_analysis.sql`.
- Added claim schemas and `services/claims/analysis.py`.
- Added claim-analysis POST/GET submission routes.
- Integrated the latest claim evidence into rubric relevance and HITL review detail.
- Added student and supervisor claim-evidence UI.
- Added unit and integration tests.
- Updated architecture, project plan, development plan, and memory.

## What changed

The project now stores immutable claim-analysis runs tied to parsed thesis versions. The
local analyzer extracts factual, quantitative, causal, and comparative claims; aligns
same-paragraph citations to bibliography records and current reference verification;
records support and factuality states; estimates argument strength; and flags conservative
possible contradictions. No thesis content is sent to an external model.

Claim signals support review and scoring but never issue final truth or academic judgments.
Unsupported, uncertain, conflicting, or logically inconsistent claims remain human-review
signals. Rubric relevance uses claim alignment when present and retains the earlier coverage
proxy when claim analysis has not run.

## Verification

- Claim unit and integration tests passed.
- Full backend suite passed.
- Frontend TypeScript/Vite production build and ESLint passed.
- Migration 019, live API health, Docker services, and diff validation checked.

## Remaining risks and notes

- Logical consistency uses a conservative lexical/negation heuristic, not semantic entailment.
- External reference verification corroborates source metadata; it does not prove every
  statement made about that source.
- Domain-specific factual databases and model-based argument evaluation remain future work.
