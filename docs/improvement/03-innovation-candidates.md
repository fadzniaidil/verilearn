# Innovation Candidates

> **Status — 2026-09-19.** Candidates 1–5 have shipped. 6 remains deferred
> pending an institutional privacy decision; 7 remains rejected. Nothing on this
> list is open work.

New capabilities, each with a recommendation. The test applied to every idea was
the same: *does this serve a supervisor making an academic judgement, or a
student learning to cite honestly?* Ideas that only make the system look more
capable are recorded as rejected, with the reason.

| # | Candidate | Recommendation |
| --- | --- | --- |
| 1 | Tell the student what the AI actually found | **Shipped** |
| 2 | Defensible evidence packet | **Shipped** |
| 3 | Reviewer triage order inside a submission | **Shipped** |
| 4 | Detached-vault and unavailable-check banner | **Shipped** |
| 5 | Version-diff view for the student | **Shipped** |
| 6 | Cross-student fabrication signal | **Defer** |
| 7 | Confidence-weighted auto-approval expansion | **Reject** |

---

## 1. Tell the student what the AI actually found · **Shipped**

**Observed.** In the verified run the student was shown, for a fabricated
reference and for a real one, the same sentence: *"The reference could not be
matched in Crossref during review."* The system had separately concluded
`likely_fabricated` for one and `likely_genuine` for the other. That conclusion
reached the database and never reached the student.

Fixing the query (P0.4) is necessary but not sufficient. The remaining question
is what the student is told once the right row is selected.

**Proposal.** Three distinct messages, because they call for three different
student actions:

- `likely_fabricated` → *This source could not be found in any index, and an
  automated check suggests it may not exist. Verify you can retrieve the
  original, or replace it. Your supervisor has been asked to review this.*
- `indeterminate` → *This source is not indexed, which is normal for books,
  theses, and regional journals. Be ready to show where you accessed it.*
- `likely_genuine` but unconfirmed → *Crossref could not confirm this, but the
  record looks consistent with a real work. No action needed unless your
  supervisor asks.*

**Why it belongs in this product.** This is the "Learning Cycle" stage of the
cycle. A student who is told only "not matched" learns to distrust the tool;
one who is told which of their sources is probably invented learns what
fabrication looks like. The distinction is already computed — it costs nothing
new to say it.

**Constraint.** Keep the existing non-authority framing. "An automated check
suggests" is the ceiling; "this is fake" is not available to the system.

---

## 2. Defensible evidence packet · **Shipped**

**Observed.** The audit trail is genuinely good — 19 events across the verified
run covered upload, parse, verification, plausibility, claim analysis, routing,
decision, and feedback. But there is no way to *produce* it. No export route
exists.

**Proposal.** One authenticated route rendering everything already stored for a
submission version: the draft's metadata, each reference with its Crossref
result and AI assessment, the rubric with its written explanations, the risk
assessment and its uncertainty flags, the supervisor's decision and comment,
and the audit timeline.

**Why it belongs here specifically.** This system produces evidence used in
academic judgements, and academic judgements get appealed. When a student
contests an outcome, the institution needs the record in a form a human can
read — not a database a developer has to query. The data is complete; only the
door is missing.

`docs/development-plan.md` already lists "add audit timeline in supervisor
review detail" as a near-term item. This is that, finished properly.

**Constraint.** It is an export of stored records only. It must not recompute
anything — a packet that re-runs analysis would show a different answer than
the one the decision was made on, which is precisely the thing it exists to
prevent.

---

## 3. Reviewer triage order inside a submission · **Shipped**

**Observed.** The queue is prioritized between submissions (`priority`,
`risk_level`, and `learning_policy_applications` raising priority). Within a
submission, references are returned in `bibliography_index` order — the order
they appear in the student's document.

**Proposal.** Order the review panel by what most needs a human: likely
fabricated first, then conflicts, then uncertain, then confirmed. Keep
bibliography order available as a toggle, since a reviewer reading alongside
the draft will want it.

**Why.** Average supervisor review time per flagged submission is a stated
success metric. A reviewer who reads a 60-entry bibliography in document order
to find the three flagged entries is spending the scarcest resource in the
system on scrolling. This is a sort order, not a new capability — cheap, and it
directly serves a metric the project already committed to.

---

## 4. Detached-vault and unavailable-check banner · **Shipped**

**Observed.** `ARCHITECTURE.md` documents the failure mode plainly: with no AI
provider configured the fabrication check "is skipped silently, so a deployment
can believe references were checked when they were not". The groundwork exists
— `GET /api/research-library/vault` already reports attachment status, and a
failed plausibility run records `ai_plausibility_unavailable` per candidate.

**Proposal.** Surface it where the judgement is made. A persistent banner on
the review screen when the AI provider is unavailable or the vault is detached,
stating which checks did not run for *this* submission.

**Why.** The system's core safety property is that an unrun check stays visible
rather than passing as clean. That property currently holds in the data and is
easy to miss in the interface. The supervisor is the person who must not be
misled.

---

## 5. Version-diff view for the student · **Shipped**

The student-facing half of Gap 4
([`02-capability-gaps.md`](02-capability-gaps.md)). Once the cross-version diff
exists, show the student their own progress: what they fixed, what is still
outstanding, what is new.

**Why it belongs here.** The cycle diagram makes stage 6 "Reflection and
Revision", and reflection needs something to reflect on. "You resolved 4 of 6
issues; 2 remain from round 1" is the most direct expression of the product's
stated purpose that the data can support.

**Constraint.** Observation, never accusation — see Gap 4.

---

## 6. Cross-student fabrication signal · Defer

**Idea.** The same invented reference appearing in several students' drafts is
a strong signal — either a shared AI tool producing the same hallucination, or
a shared source. `reference_verifications` already stores enough to detect it.

**Why defer.** The integrity value is real but the privacy cost is not settled.
It means querying across students, which the project has been careful to avoid:
the supervisor dashboard deliberately omits student names and emails from the
expert-decision dataset, and coordinators and admins are excluded from thesis
text graphs "until an explicit institutional access policy exists".

Aggregate-only framing ("this reference appears in 4 drafts this semester")
might satisfy it. That is an institutional policy decision, not an engineering
one, and it should be made before anything is built. Recorded so the idea is
not lost.

---

## 7. Confidence-weighted auto-approval expansion · Reject

**Idea.** Use accumulated expert agreement to widen the auto-approval band —
approve medium-risk drafts when the model has been reliable for that
supervisor.

**Why rejected.** It contradicts a governing rule stated in three places.
`AGENTS.md` and `CLAUDE.md` require medium-risk cases to reach a human;
`ARCHITECTURE.md` states the learning loop "must never widen autonomous
approval for high-risk or low-confidence cases"; and `services/learning/policy.py`
enforces it in code, where the policy can change priority and explicitly cannot
change "risk bands, confidence, uncertainty escalation, or auto-approval
eligibility".

Recorded here because it is the obvious thing to propose once agreement data
exists (Gap 2), and the answer should be written down before someone proposes
it. Better reliability data is a reason to trust the *prioritization*, not a
reason to remove the human.

---

## A note on what was not proposed

Several capable-sounding additions were considered and left out because they
serve the system rather than its users: semantic similarity search across
theses, a model-scored "writing quality" signal, and automated severity
weighting of claim types. Each would add a number that no one is accountable
for and that no supervisor asked for.

The project's own instruction is the right filter, and it is worth keeping in
view when this list is revisited:

> Prefer boring, auditable implementation over clever automation.
