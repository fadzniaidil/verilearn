# 2026-08-14 — Backend test coverage for scoring, routing, verification, feedback

User instruction (verbatim): "can you improve the frontend, backend and database."
This log covers the backend slice of that request, scoped to `backend/app/{api,core,schemas,services,tests}/`.

## Changed Files

- `backend/app/tests/test_scoring_routing.py` (new)
- `backend/app/tests/test_reference_verification.py` (new)
- `backend/app/tests/test_feedback_generation.py` (new)

No application code under `backend/app/` was modified — only tests were added.
`backend/app/db/migrations/` was not touched (owned by the database agent).
`frontend/` and `docs/` were not touched.

## What Changed

Before this change, `backend/app/tests/` had two files: `test_health.py` and
`test_submissions.py`. `test_submissions.py` is a large integration suite that
already exercises scoring, routing, review-queue, expert decisions, audit
events, and student feedback end-to-end through the FastAPI TestClient against
a real Postgres test database (`hitl_svf_test`) — but the pure decision logic
itself (rubric point tables, risk bands, verification-status classification,
feedback text generation) had no direct unit coverage, so failures there could
only be diagnosed indirectly through full HTTP round trips.

Added three new unit-test files that call the private pure functions directly
— no DB, no network, fast and deterministic:

### `test_scoring_routing.py` (`app/services/scoring/routing.py`)
- `_existence_points`, `_credibility_points`, `_accuracy_points`,
  `_round_criterion`: rubric point tables for every verification status.
- `_relevance_score`: citation/reference coverage proxy, including the
  zero-count edge case.
- `_overall_confidence`: no-confidence-samples floor, unparsed-document
  penalty, limited-relevance penalty, and the 0.0–0.99 clamp.
- `_classify_risk`: all three risk bands (0–8 high, 9–14 medium, 15–20 low)
  per `AGENTS.md`, the high-confidence auto-approval threshold and its
  boundary (`HIGH_CONFIDENCE_THRESHOLD`), and that any review-worthy
  uncertainty flag forces human review even at a perfect score/confidence.
- `_review_worthy_flags`: confirms `limited_relevance_analysis` is the only
  flag excluded from forcing review.
- `_calculate_rubric`: confirms `unverified_references_present` is flagged
  when any reference has no verification status, and that
  `total_score` is the sum of the four criteria.

### `test_reference_verification.py` (`app/services/references/verification.py`)
- `_assess_crossref_match` covering: full match → `verified`; no Crossref
  work → `not_found`; a lookup exception (network/HTTP failure, as produced
  by `CrossrefClient._request`'s `except Exception` branch) → `lookup_failed`
  with **zero confidence**, never a false `verified`; DOI mismatch →
  `conflict` with `doi_conflict`; publication-year mismatch → `conflict` with
  `publication_year_conflict`; weak/no-DOI matches → `uncertain`, never
  `verified`; and that confidence is always clamped to `[0.0, 0.99]`.

### `test_feedback_generation.py` (`app/services/feedback/student.py`)
- `_feedback_issues` for every verification status (`verified` clean,
  `not_found`, `conflict`, `lookup_failed`, `uncertain`, missing/`None`,
  and `verified` with residual flags), plus the "no issues" placeholder.
- `_revision_suggestions` for `revision_required`, `reject`, and `approve`
  decision types, including that supervisor comments are echoed back.
- `_summary` asserts the text explicitly states automated checks "do not
  replace academic judgement" — a direct check on the HITL non-autonomy rule
  from `AGENTS.md`.

## Defects Found

No incorrect *behavior* was found in the scoring, routing, verification, or
feedback logic — all risk-band boundaries, confidence clamps, and status
transitions matched the documented rules in `AGENTS.md`/`CLAUDE.md` on first
test run (one test file needed a fixture-data fix on my side, not a product
fix — see Notes).

One error-handling inconsistency worth flagging, not fixed (see Remaining
Risks below): `score_and_route_submission` in `routing.py` raises the same
`KeyError` for "submission has no parsed document" and for "submission was
parsed but produced zero references," and the route handler
(`app/api/routes/submissions.py`) maps both to the same 404 "Submission not
found." A submission that exists and was parsed, but simply has no reference
list, gets misreported as not found. This is pre-existing behavior, not
something introduced by this change.

Network/API failure handling was already correct: `CrossrefClient._request`
wraps the whole HTTP call in `try/except Exception` and converts any failure
into a `CrossrefLookup` with `error_message` set and `work=None`, which
`_assess_crossref_match` turns into `lookup_failed` (confidence 0.0, flagged
`crossref_lookup_failed`) rather than a false verification or an unhandled
500. This is now covered by
`test_network_or_api_error_is_lookup_failed_not_verified`.

## Verification

Ran from `backend/`:

```
uv run pytest -q
```

Output:

```
..............................................s......................    [100%]
=============================== warnings summary ===============================
.venv/lib/python3.12/site-packages/fastapi/testclient.py:1
  .../starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
68 passed, 1 skipped, 1 warning in 12.01s
```

(The 1 skip is `test_upload_docx_creates_markdown_review_copy`, pre-existing,
guarded by `pytest.importorskip("docling")` — Docling is an optional extra
not installed locally, per `CLAUDE.md`.)

Confirmed the running dev server is unaffected (no application code changed):

```
curl -s localhost:8000/api/health
{"status":"ok","service":"hitl-svf-backend"}
```

## Schema Changes Needed From the Database Agent

None. No schema change was required for this work.

## Deliberately Left Alone

- **The `KeyError` conflation in `routing.py`** described above — fixing it
  would mean either introducing a distinct exception type/status code or
  changing the "Submission not found" message, which is a judgment call
  about API error semantics best made with the frontend agent since it is
  concurrently building against these exact error responses. Flagging here
  instead of changing it silently.
- **Full end-to-end integration tests** (HTTP → Postgres) for review-queue
  listing, expert-decision persistence with audit events, and the supervisor
  dashboard — these already exist in `test_submissions.py`
  (`test_review_queue_lists_and_shows_flagged_evidence`,
  `test_review_decision_persists_and_audits`,
  `test_supervisor_dashboard_aggregates_review_and_decision_data`, etc.) and
  were not duplicated; the new unit tests complement them by isolating the
  pure decision logic those integration tests exercise indirectly.
- **Duplication in `routing.py` / `queue.py`** (e.g. `_get_rubric_score` /
  `_get_rubric_score_for_risk`, `_get_risk_assessment` appearing in both
  modules with nearly identical SQL) — real but modest duplication. Left
  alone this pass to keep the change additive and test-focused; consolidating
  it would touch both modules' data-access shape and is better done as a
  dedicated refactor with its own review.
