# 2026-09-17 — P2: making the system's claims measurable

P2 of `docs/improvement/01-remediation-plan.md`. Suite: **213 passed** (was 194).
Frontend build and lint clean. Closes capability gaps 2 and 3.

## P2.1 — Agreement and calibration metrics

`services/supervisors/dashboard.py` gains three figures, computed from the
per-reference verdicts P1.3 introduced and from the `overrides_routing` flag the
system has always had and never aggregated:

- `reference_verdict_totals` — judged / unjudged / agree / disagree / unsure.
- `reference_check_accuracy` — agreement grouped by what the check said. This is
  where detection quality becomes visible: agreement on `likely_fabricated` is the
  framework's precision on the thing it exists to catch.
- `routing_calibration` — override rate by confidence band, with the routing
  threshold (0.82) as a band boundary so the split relates to a real decision.

Three rules, because a misleading metric here is worse than none:

- **`unjudged` is reported, never folded in.** Silence is not agreement.
- **`unsure` is excluded from the denominator**, not counted against the check.
- **A rate over an empty denominator is `null`**, and the UI leads with counts so a
  handful of verdicts cannot read as a settled percentage. Empty bands still show.

Read from the frozen `assessed_status` on the verdict row, not by re-joining
`reference_verifications`, so the figures stay correct after later runs add rows.

## P2.2 — Configurable thresholds with recorded provenance

`settings.high_confidence_threshold` (0.82) and `settings.high_coverage_threshold`
(0.85) replace the hardcoded constants, read **at call time** so a change applies
to the next decision rather than the next restart.

Migration 032 adds `risk_assessments.high_confidence_threshold`, written on every
routing decision. Existing rows keep NULL and are deliberately **not** backfilled.

Tested: raising the threshold cannot widen auto-approval for flagged cases — a
review-worthy flag routes to a person whatever the threshold says.

## P2.3 — Supervisor rubric override

Migration 033 adds `rubric_score_overrides`; `services/review/overrides.py` and
`POST /api/review-queue/{id}/rubric-override` (supervisor-only).

- The engine's score is **never altered**. Prior analysis records are not
  overwritten, and the gap between engine and expert is the signal that makes
  rubric weights improvable.
- A reason is **required** — a correction nobody explained is not auditable.
- Overrides accumulate; a later one does not erase an earlier one.
- An override **does not re-run routing**. Re-deriving a risk band from a
  correction would let it quietly auto-approve a draft.

## A real bug found while building P2.1

The metrics came back empty, which led to `create_expert_decision` re-initialising
`supervisor_id = None` immediately after receiving it from the route. Decisions
posted without a `supervisor_email` in the body were recorded **with no author**,
and their audit events carried a null actor. The P0 claim that identity comes from
the session was therefore only true by accident, whenever the client happened to
send an email.

Fixed, with two regression tests: one asserting attribution from the session with
no body email, one asserting a body-supplied supervisor cannot displace it.

Also fixed: `test_review_decision_persists_and_audits` asserted on "the most
recent audit event" when several share a transaction timestamp — the same
timestamp-tie class as review Finding 4. It now selects the event by name.

## Verification

- `uv run pytest` → 213 passed; `npm run build` and `npm run lint` clean.
- Live in the browser: recorded a rubric correction (15/20 against an engine score
  of 7/20) and confirmed in the database that the engine score and the routing
  decision were both untouched:

```
corrected | engine | routing_decision       | risk_level
15        | 7      | human_review_required  | high
```

- Dashboard renders: "1 agreed · 1 disagreed · 1 unsure — 50% agreement over the 2
  that took a side", "2 references in decided drafts have no human verdict. They
  are not counted as agreement", `Likely Fabricated (AI) 1/1 agreed`, and empty
  confidence bands shown as "no decisions".
- The threshold line correctly does **not** appear on pre-migration assessments.

## Remaining risk / notes

- `services/learning/policy.py` still reads only `decision_type` counts. The finer
  signal is now available and was deliberately not wired in: widening what the
  learning loop consumes is a policy decision, not a refactor, and
  `ARCHITECTURE.md` forbids it widening autonomous approval.
- Verdicts remain limited to the first six references (`ReviewDetailPanel` renders
  `references.slice(0, 6)`), so `unjudged` will stay non-zero on long
  bibliographies for a UI reason rather than a supervisor's choice.
- The dashboard panel lives on the supervisor review page, not `/dashboard`.
- Calibration currently uses `overrides_routing` only, which is approvals against
  routing. Disagreement in the other direction — rejecting something routing was
  relaxed about — is not yet counted.
