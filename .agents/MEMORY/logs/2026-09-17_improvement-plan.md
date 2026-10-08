# 2026-09-17 — Improvement plan from the flow verification review

## Scope

Planning document only; no application code changed. Built on
`docs/review/` and verified against the code before writing — every "this is
missing" claim was checked with a search or a schema inspection first.

## Changed files

- `docs/improvement/README.md` (new) — index, ordering principle, phases
- `docs/improvement/01-remediation-plan.md` (new) — the 10 review findings as
  sequenced work (P0–P3) with done-when criteria
- `docs/improvement/02-capability-gaps.md` (new) — four verified gaps against
  the project's own mission and success metrics
- `docs/improvement/03-innovation-candidates.md` (new) — 7 candidates, each
  marked adopt / defer / reject

## Verification performed before writing

- `expert_decisions` columns inspected: no per-reference or per-claim human
  verdict exists; all 22 live tables listed and checked.
- `grep -ri inattention app` → one match, a Literal in
  `services/claims/ai_provider.py:24`. No cross-version comparison anywhere in
  `app/services/`.
- `grep -ri agreement app` → one unrelated rubric explanation string.
- `HIGH_CONFIDENCE_THRESHOLD = 0.82` and `coverage >= 0.85` confirmed as
  hardcoded constants, while both plan documents still list the threshold as an
  open decision.
- `services/learning/policy.py:28-40` confirmed to read only `decision_type`
  counts per supervisor.
- `test_feedback_generation.py` confirmed to test the pure formatter, not the
  query that carries review Finding 4.
- `frontend/package.json` confirmed to have no test runner.
- `ARCHITECTURE.md` "26 live tables" is stale — the database has 22, and that
  section's own table list names 22.

## Key conclusion

The most consequential issue is structural, not a bug: the AI records a verdict
per reference while the human records one per submission. Nothing stores which
AI flags the expert agreed with. That single asymmetry makes four of the nine
stated success metrics uncomputable, caps the learning loop at priority-only,
and leaves the rubric and routing thresholds unvalidated. Per-reference verdict
capture (P1.3 / Gap 1) is therefore the highest-leverage addition, and P2
depends on it.

## Remaining risks / notes

- The plan proposes a `reference_review_verdicts` table as a sketch, not a
  final schema; column names and the claim-level equivalent need design.
- Candidate 6 (cross-student fabrication signal) is deferred pending an
  institutional privacy decision, not an engineering one.
- Candidate 7 (widening auto-approval) is recorded as rejected so the argument
  exists in writing before someone proposes it.
- Adding a frontend test runner means a new dependency; flagged as a
  maintainer decision rather than assumed.
