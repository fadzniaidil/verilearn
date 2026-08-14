# 2026-08-14 — Fix misleading 404 on the score endpoint

## Changed Files

- `backend/app/services/scoring/routing.py`
- `backend/app/services/scoring/__init__.py`
- `backend/app/api/routes/submissions.py`
- `backend/app/tests/test_scoring_routing.py`

## What Changed

`score_and_route_submission` raised a bare `KeyError` for two different situations,
and the route mapped both to `404 "Submission analysis with extracted references not
found"`:

1. The submission or its parsed document genuinely does not exist.
2. The submission exists and was parsed, but zero references were extracted.

Case 2 is not a missing resource. Telling a supervisor the submission was not found
when it exists and was analyzed sends them looking for the wrong problem — the real
issue is parsing output that produced no references.

Changes:

- Added `NoReferencesToScoreError` in `app/services/scoring/routing.py`, raised only
  for case 2, carrying `submission_id`.
- Removed the dead `parsed_document is None` branch: `_latest_parsed_document` already
  raises `KeyError` before that check could ever be true.
- Exported the new exception from `app.services.scoring`.
- `POST /api/submissions/{id}/score` now returns `409` with an actionable message for
  case 2, and keeps `404 "Submission or analysis not found"` for case 1.
- Added a regression test asserting the empty-reference path raises
  `NoReferencesToScoreError` and not `KeyError`.

The frontend already surfaces the response body in `parseResponse`, so the clearer
message reaches the UI with no frontend change.

## Verification

- `uv run pytest` → `69 passed, 1 skipped, 1 warning` (was 68 passed before the new
  regression test).
- `curl -s localhost:8000/api/health` → HTTP 200 with the live `--reload` server.

## Notes / Risks

- This is a deliberate API behavior change: a client that treated the parsed-but-empty
  case as `404` now sees `409`. No frontend code branches on that status, so nothing
  needed updating.
- Deferred from the same review: `routing.py` and `review/queue.py` still carry
  near-identical `_get_rubric_score` / `_get_risk_assessment` SQL. Left alone to keep
  this change narrow.
