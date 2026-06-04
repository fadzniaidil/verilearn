# 2026-06-02 Milestone 5 Rubric Routing

Changed files:

- `backend/app/api/routes/submissions.py`
- `backend/app/db/migrations/004_scoring_routing.sql`
- `backend/app/schemas/scoring.py`
- `backend/app/services/scoring/__init__.py`
- `backend/app/services/scoring/routing.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/submissions.ts`
- `frontend/src/App.tsx`
- `docs/development-plan.md`
- `MEMORY.md`
- `.logs/2026-06-02_milestone-5-rubric-routing.md`

Summary:

- Added rubric score persistence for existence, credibility, relevance, accuracy, and total score.
- Added risk assessment persistence with risk level, confidence, routing decision, priority, explanation, and uncertainty flags.
- Added review queue item creation for human-review-required cases.
- Added `POST /api/submissions/{id}/score`.
- Added scoring and routing service that uses parser output plus latest Crossref verification results.
- Added frontend controls and display for rubric score, criterion scores, risk level, routing state, queue state, and uncertainty flags.
- Added tests for low-risk auto-approval, medium-risk review routing, and high-risk priority review routing.

Verification:

- Ran `uv run pytest` in `backend/`: 10 passed, 1 upstream deprecation warning from FastAPI/Starlette TestClient.
- Ran `npm run build` in `frontend/`: build passed.

Notes:

- Relevance scoring is intentionally limited during the MVP and should be replaced or supplemented by claim-evidence analysis in a later milestone.
- The routing service preserves human review for medium-risk, high-risk, low-confidence, uncertain, and conflicting cases.
- The system still does not make final academic judgements for flagged cases.
