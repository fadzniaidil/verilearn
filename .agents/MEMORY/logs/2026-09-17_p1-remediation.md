# 2026-09-17 — P1 remediation: a trustworthy record

P1 of `docs/improvement/01-remediation-plan.md`. Suite: **194 passed** (was 186).
Frontend build and lint clean.

## P1.1 — `/verify` returns post-verification state

`run_ai_verification` re-reads the parsed document as its last step, via the new
`parsing.reload_parsed_document`. The response previously embedded the parse-time
snapshot, so every reference carried a null `latest_verification` while the
response's own summary counted them.

Test: `test_verify_response_carries_the_verification_evidence` — asserts the
embedded references match a later `GET /analysis`.

## P1.2 — Pipeline audit events name an actor

`actor_user_id` threaded from the five analysis routes through
`run_ai_verification` into `analyze_submission`, `verify_references_for_submission`,
`assess_unverified_references`, `analyze_claims`, `score_and_route_submission`, and
`create_feedback_for_decision` — six audit insert sites that previously wrote NULL.
All keep the parameter optional so scripts and tests can drive them directly.

Test: `test_analysis_audit_events_record_who_ran_them`.

## P1.3 — Per-reference supervisor verdicts (the gap the plan was built around)

**Migration 031** adds `reference_review_verdicts`: `agree` / `disagree` /
`unsure` per reference, tied to one `expert_decision_id`, with the judged
verification row and its `assessed_source`/`assessed_status` frozen onto the row.

Design rules, enforced and tested:

- Optional — a supervisor may decide without triaging a whole bibliography.
- **Absence is not agreement.** No default verdict; an unjudged reference was not
  confirmed by a human and no metric may read it as confirmation.
- Insert-only; a later decision writes new rows.
- A verdict naming a reference outside the reviewed draft is refused (422) and the
  whole decision is rejected, not partially applied.

Backend: `ReferenceVerdictCreate`/`ReferenceVerdictDetail` schemas,
`_record_reference_verdicts` + `list_reference_verdicts` in `review/queue.py`,
`UnknownReferenceVerdictError` → 422. Verdicts are returned on every read of a
decision, so they are evidence rather than write-only data.

Frontend: `ReferenceVerdictControl` in `ReviewDetailPanel` — three buttons per
reference, unset by default, clicking the selected one clears it back to
"not judged". A line above the decision buttons states how many were judged and
that the rest are recorded as not individually checked. Prior verdicts show in the
decision history.

## A bug found while verifying in the browser

Two verdict clicks landing in the same React batch silently lost one: the handler
built the next state from `props.decisionForm`, a stale snapshot. A supervisor
clicking quickly down a list would lose a verdict with no sign it happened —
exactly the failure the backend refuses via `UnknownReferenceVerdictError`.
Fixed by widening `setDecisionForm` to `Dispatch<SetStateAction<...>>` and using
functional updates in both the verdict and comments handlers. Re-verified: three
zero-delay clicks now all survive.

## Verification

- `uv run pytest` → 194 passed; `npm run build` and `npm run lint` clean.
- Live end-to-end in the browser: signed in as supervisor, opened a routed case,
  recorded three verdicts, submitted a revision decision, and confirmed the rows:

```
disagree | ai_plausibility | likely_genuine      | Attention is all you need
agree    | ai_plausibility | likely_fabricated   | Spectral hallucination indices...
unsure   | ai_plausibility | indeterminate       | Reference integrity in the age...
```

## Remaining risk / notes

- **Verdicts are limited to the first six references**: `ReviewDetailPanel`
  renders `references.slice(0, 6)`. A longer bibliography cannot be fully judged.
  Fixing this belongs with innovation candidate 3 (triage ordering), which decides
  what the top of that list should be.
- Nothing aggregates the verdicts yet. Agreement rate, detection rate, and
  false-positive rate are now computable and are not computed — that is P2.
- The lateral in `_record_reference_verdicts` prefers the `ai_plausibility` row as
  the assertion being judged when both exist, on the basis that it is the second
  opinion layered on the Crossref record. If a supervisor is understood to be
  judging the Crossref result instead, that preference is the line to change.
- `services/learning/policy.py` still reads only `decision_type` counts; it was
  deliberately not touched, since widening what the learning loop consumes is a
  policy decision, not a refactor.
