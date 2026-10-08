# Capability Gaps

> **Status — 2026-09-17.** Gaps 1, 2 and 3 are **closed**.
>
> - Gap 1 — `reference_review_verdicts` (migration 031) captures the
>   supervisor's per-reference verdict, recorded on the review screen.
> - Gap 2 — agreement and calibration are computed on the supervisor dashboard.
> - Gap 3 — thresholds are configuration, read at call time, and the value in
>   force is recorded on every risk assessment (migration 032).
>
> - Gap 4 — cross-version comparison ships as `services/versions/`, with an
>   operational definition of inattention tied to stored feedback records.
>
> All four gaps are closed.

What the project promises and does not yet have. Measured against its own
documents — `docs/project-plan.md`, `AGENTS.md`, and the framework's own title
— not against an external notion of completeness.

Each gap states how it was verified, so none of it rests on assumption.

---

## Gap 1 — The human verdict is coarser than the AI verdict — **CLOSED**

**This was the structural issue the rest of the plan depends on.** The analysis
below is kept as the record of why the table exists; what shipped is described
in `ARCHITECTURE.md` under Layer 5.

**Verified.** `expert_decisions` has exactly these columns:

```
id, review_queue_item_id, submission_id, risk_assessment_id,
supervisor_id, decision_type, comments, overrides_routing, created_at
```

There is no per-reference or per-claim human judgement anywhere in the schema —
all 22 live tables were listed and checked.

So the asymmetry is:

| | Granularity |
| --- | --- |
| What the AI asserts | one verdict **per reference** (`verified`, `not_found`, `likely_fabricated`, `indeterminate`, …) and per claim |
| What the human records | one verdict **per submission** (`approve` / `reject` / `revision_required` + a free-text comment) |

In the verified run the system made five reference-level assertions; the
supervisor's response was one word plus a sentence. Nothing in the database
says which of those five the supervisor agreed with.

### What this silently costs

**Four of the nine success metrics in `docs/project-plan.md` cannot be
computed.** Not "are not computed yet" — cannot be, from the data as stored:

- *Percentage of fake or invalid references detected* — needs a human verdict
  per reference.
- *False positive rate for valid references* — same.
- *Agreement rate between AI risk classification and expert decisions* — the
  closest existing measure is `_confidence_by_decision()`
  (`app/services/supervisors/dashboard.py:108`), which averages AI confidence
  per decision type. That is not agreement; it cannot distinguish "the AI was
  right and the supervisor confirmed it" from "the AI was wrong about
  everything and the supervisor rejected the draft for an unrelated reason".
- *Reduction in repeated citation mistakes across thesis versions* — needs
  Gap 4 as well.

**The learning loop is capped by it.** `get_learning_evidence()`
(`app/services/learning/policy.py:28-40`) reads exactly one thing: counts of
`decision_type` per supervisor. The `priority-v1` policy can therefore only
raise priority. `ARCHITECTURE.md` presents that narrowness as a safety
choice — and it is a correct one — but it is also the only thing the current
schema makes possible. There is no finer signal available to learn from, safely
or otherwise.

**The rubric and the thresholds are unvalidated.** `HIGH_CONFIDENCE_THRESHOLD =
0.82` and the `0.85` coverage constant are asserted, never checked against
outcomes, because no outcome is recorded at the grain they operate on.

### Proposal

Add a per-reference (and later per-claim) human verdict, captured in the review
screen the supervisor already reads. Sketch, not a final schema:

```
reference_review_verdicts
  id
  expert_decision_id     -- ties the verdict to one decision, preserving the
                         -- "never overwrite" rule: a new decision writes new rows
  reference_id
  reference_verification_id  -- the exact AI row being judged
  verdict                -- agree | disagree | unsure
  note                   -- optional, free text
  created_at
```

Design constraints that follow from existing project rules:

- **Optional, never blocking.** A supervisor who records only the submission
  decision must still be able to finish. Forcing per-reference triage on a
  100-entry bibliography would make review slower, and reduced review time is
  itself a stated success metric.
- **Insert-only**, like every other analysis record. A later decision adds
  rows; it never edits earlier ones.
- **Default to the AI's verdict being unconfirmed**, not agreed. Absence of a
  human verdict is not agreement — treating it as agreement would manufacture
  exactly the false confidence the framework exists to prevent.

The review UI already puts the flagged reference beside its evidence. Three
buttons on a row the supervisor is looking at anyway is a small ask for the
metric it unlocks.

**Cost:** one migration, one write path, one read path, UI on an existing
panel. **Unlocks:** Gaps 2 and 3 entirely, and Gap 4's definition of a
"repeated" mistake.

---

## Gap 2 — Nothing measures whether the AI is right — **CLOSED**

**Verified.** A search for "agreement" across the backend returns one match, in
an unrelated rubric explanation string
(`app/services/scoring/routing.py:306`). The supervisor dashboard computes
submission counts, risk trends, decision outcomes, average confidence by
decision, and common issues — no accuracy, precision, recall, or calibration.

**Why it matters here specifically.** This system asks supervisors to trust a
risk score. It currently cannot tell them, or itself, how often that score has
been right. `overrides_routing` — derived when a supervisor approves something
that routed to review (`app/services/review/queue.py:124`) — is the one
existing disagreement signal, and it is stored but never aggregated.

**Proposal (after Gap 1).** A calibration view: for each confidence band, how
often did the supervisor agree? If drafts scored at 0.9 confidence are
overturned as often as those at 0.5, the number is decoration and should be
either fixed or removed from the reviewer's screen. Start by aggregating
`overrides_routing`, which needs no new schema — that alone is a real,
cheap first metric.

---

## Gap 3 — Routing thresholds are hardcoded and unvalidated — **CLOSED**

**Verified.** `HIGH_CONFIDENCE_THRESHOLD = 0.82`
(`app/services/scoring/routing.py:16`) and a `coverage >= 0.85` constant
(`:376`). Both `docs/project-plan.md` and `docs/development-plan.md` list
"What confidence threshold should trigger human review?" as an **open
decision** — it was answered in code and never resolved in the documents.

**Why it matters.** The threshold decides whether a draft is auto-approved.
Auto-approval is the one place the system acts without a human, so it is the
one constant that most deserves to be explicit, configurable, and recorded.

**Proposal.**

1. Move both constants into configuration, with the current values as
   defaults — a change in threshold should not require a code deploy.
2. **Record the threshold that produced each routing decision** on the risk
   assessment. Without it, a decision audited a year later cannot be
   reconstructed: the row says `low risk, auto-approved` but not what
   "high confidence" meant that day.
3. Resolve the open decision in the plan documents once Gap 2 gives it an
   evidence base.

Point 2 is worth doing even if 1 and 3 wait — it is additive and cheap, and
auditability is a stated non-negotiable.

---

## Gap 4 — Half the mission is not implemented — **CLOSED**

**Verified.** The framework's title is "AI Hallucination **vs** Student
Inattention Detection Framework". A search for "inattention" across the entire
backend returns exactly one match: a `Literal` value,
`"possible_student_inattention"`, in the optional LLM claim assessment schema
(`app/services/claims/ai_provider.py:24`).

That means inattention is detected only when the optional LLM enhancement is
enabled, only per claim, and only within a single version. A search for
cross-version comparison (`previous_version`, `prior_version`, `repeated`,
`recurrence`) returns nothing in `app/services/`.

**Why this is the interesting gap.** Inattention is not a property of a
document. It is a property of a *sequence* of documents: the student was told
about a problem and the next version still has it. That is what separates it
from hallucination, and it is the thing a supervisor most wants to know before
a viva.

**The data already exists.** This is why the gap is worth closing:

- `thesis_versions` is a complete, immutable ledger — verified: four versions
  survived the review run with nothing overwritten.
- Every `parsed_document`, `document_reference`, and `reference_verification`
  is traceable to exactly one version.
- `student_feedback` records what the student was told, and when.

So "which flagged issues from round N are still present in round N+1?" is a
join over records that are already there. It needs **no new AI, no external
call, and no new analysis** — only a comparison service and a place to show it.

**Proposal.** A version-diff service producing, per resubmission:

- issues **resolved** since the last version,
- issues **still present** after feedback — the inattention signal,
- issues **newly introduced**.

Operational definition to adopt deliberately: *inattention is a flagged issue
that survives a round of feedback the student has seen.* Concrete, auditable,
and derived from stored records rather than inferred by a model.

Two cautions, both of which follow from existing project rules:

- Matching a reference across versions is not trivial when the student edits
  the text — match on DOI first, then normalized title, and **mark the
  uncertain cases uncertain** rather than guessing. The same discipline
  `services/references` already applies.
- Present it as a pattern for a supervisor to interpret, never as an accusation.
  `AGENTS.md` requires that feedback not imply the AI has final academic
  authority, and "you ignored this" is a judgement, not an observation. "This
  reference was flagged in v2 and is unchanged in v3" is the observation.
