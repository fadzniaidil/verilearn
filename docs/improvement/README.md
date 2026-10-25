# Improvement Plan

Created 2026-09-17, from the live verification in [`docs/review/`](../review/README.md).

Every item here was checked against the code before being written down. Where
this plan says something is missing, it means a search was run and nothing was
found — not that it was assumed absent. Where a line number is cited, the claim
can be checked in one step.

| Document | Contents |
| --- | --- |
| [`01-remediation-plan.md`](01-remediation-plan.md) | The ten review findings, sequenced into shippable work with done-when criteria. |
| [`02-capability-gaps.md`](02-capability-gaps.md) | What the project promises but does not yet have — measured against its own mission and success metrics. |
| [`03-innovation-candidates.md`](03-innovation-candidates.md) | New ideas, each with a recommendation: adopt, defer, or reject. |

`student-page-layout-improvements.md` (2026-06-05) is the previous improvement
document. Its recommendations — a step-based workflow header, one primary task
card, progressive disclosure — were implemented in the student submission
ledger redesign. It is kept for history; it is not open work.

## The ordering principle

This is an academic integrity instrument. Two things rank above everything
else, and they set the order of the whole plan:

1. **A student's thesis must not be readable by the wrong person.** Today it is
   (Finding 1). Nothing else matters until that is closed.
2. **A flag shown to a student or supervisor must be the flag the system
   actually produced.** Today the student can be shown either the Crossref row
   or the AI row depending on a tie in a timestamp (Finding 4).

After those: make the system's own claims measurable. The project defines nine
success metrics and currently cannot compute four of them, because the human
verdict is recorded at a coarser grain than the AI verdict
([`02-capability-gaps.md`](02-capability-gaps.md), Gap 1). That single schema
asymmetry is the most consequential thing in this plan — it silently caps the
rubric, the routing thresholds, and the learning loop at "unvalidated".

## Sequence at a glance

| Phase | Theme | Items |
| --- | --- | --- |
| **P0** | Stop the leaks | Findings 1, 2, 3, 4 |
| **P1** | Make the record trustworthy | Findings 5, 6, 7; per-reference verdict capture |
| **P2** | Make the claims measurable | Calibration, agreement rate, configurable thresholds |
| **P3** | Close the mission gap | Cross-version inattention detection |

Phases are ordered by dependency, not by calendar. P2 cannot produce a real
number until P1's verdict capture exists; P3's definition of "inattention"
depends on P1 as well.

## What this plan deliberately does not propose

Constraints from `AGENTS.md`, `CLAUDE.md`, and `ARCHITECTURE.md` that were
treated as settled, not as open questions:

- No ORM. No container runtime. No HTTP AI providers.
- No Second Brain ingestion endpoints or tables in this repository.
- No autonomous rejection, and no widening of auto-approval for high-risk or
  low-confidence cases.
- No access-bypass sources in the crawler.

One item in [`03-innovation-candidates.md`](03-innovation-candidates.md) is
recorded specifically as **rejected** for conflicting with these.
