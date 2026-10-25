# 2026-09-23 — Response cache, and THE_COUNCIL as escalation

## The tension in the request

Two things were asked together that pull against each other: use THE_COUNCIL (five souls plus
a Chairman — six model calls where there is now one) and save AI tokens. Running a full
deliberation on every reference would multiply the cost of checking a draft five- or sixfold.

Resolved with the user before building: **council on escalation only**, **cache keyed on a
content hash**. The council is spent where the alternative is a supervisor deciding unaided;
the cache means nothing is ever asked twice.

## The cache

`services/ai_cache.py` + `ai_response_cache` (migration 037), wired into
`run_provider_prompt` — the single dispatcher every assessment already passed through, so one
cache serves reference plausibility, claim evidence and council deliberation, and no caller
can forget to use it.

The key is a sha256 of **kind + system prompt + payload + provider + model + prompt version**.
That breadth is what makes it safe rather than merely cheap: keyed on the text alone, it would
keep serving yesterday's verdict for a prompt that had since been fixed, quietly reintroducing
the bug the fix removed. The payload is serialised with sorted keys, or two identical requests
would miss each other over dict ordering and the cache would appear to work while never
hitting.

Deliberate non-behaviours:

- **A failure is never cached.** "This could not be checked" served as an answer is exactly
  the confusion the product exists to prevent, so an unavailable model is retried next run.
- **A cache error is never fatal.** Reads and writes swallow exceptions and fall through to a
  live call: losing a saving is an inconvenience, losing the check is a correctness problem.
- **`connection` is optional.** Caching is an optimisation, never a precondition for checking
  a draft.
- `invalidate(kind=...)` exists because a cache with no way to clear it is a liability when a
  prompt is fixed in a way the key cannot capture.

## THE_COUNCIL

`services/council.py` + `council_deliberations` (migration 037). Souls are **read** from
`$SECOND_BRAIN_VAULT_DIR/THE_COUNCIL/SOULS/` — the vault owns them, and editing the council
belongs to that repository's tooling, not here. Members are consulted first, then the Chairman
synthesises with their responses in front of it.

Escalation triggers (`_escalation_reason` in `references/verification.py`), all three being
cases where a supervisor would otherwise get no help from the number alone:

- the assessment came back `indeterminate`;
- confidence below `council_escalation_confidence` (0.55 — set against observed output, where
  single-model checks on unconfirmable references returned 0.35–0.50);
- `likely_fabricated`, escalated **despite** being confident: it is the assertion with the
  worst consequence if wrong and the one a student is most likely to contest, so an
  adversarial second reading earns its cost.

Constraints that matter:

- **It advises; it never decides.** No routing decision, rubric score or academic outcome is
  derived from a verdict. A council that could move those would be a second automated
  authority, which is what this product refuses to build.
- Every member's response is stored, not just the synthesis — the disagreement is what
  justified escalating, and it is what a supervisor needs to judge whether to trust the
  Chairman.
- `partial` is its own status: members spoke, nobody synthesised. Reading that as complete
  would overstate it.
- A detached vault means no council, not an error. A council failure never fails the caller;
  the reference has already been assessed.
- Deliberations go through the same dispatcher, so they are cached too: escalating an
  unchanged reference twice costs nothing the second time.

## Verification

`tests/test_ai_cache_and_council.py` (15 tests): identical request never reaches the model;
**five parametrised cases** proving payload, provider, model, prompt version and system prompt
each miss the cache; a failure retried rather than remembered; no-connection still runs; hits
counted; targeted invalidation. Council: detached vault returns None; all four members
consulted and kept; failure recorded as `failed` rather than vanishing; `partial` without a
Chairman; a repeat deliberation costing five calls rather than ten.

Confirmed the real vault resolves: `council_available()` is True against
`research_project/second-brain/THE_COUNCIL`.

## Follow-up: the verdict on the review panel

`ReviewQueueDetail.council_deliberations` (schema + `_get_council_deliberations` in
`services/review/queue.py`), and a `CouncilSection` in `ReviewDetailPanel`.

- Scoped to the **submission**, not the queue item: a deliberation is about a reference, and
  the same reference survives across versions and review rounds. Tying it to one queue item
  would hide a reading the supervisor already paid for.
- **Placed above the decision controls.** The first draft put it below them, which the
  browser check caught: a reviewer who meets Approve/Reject before reading the second opinion
  has already been nudged toward an answer. Order is now claim evidence → council → decision.
- Collapsed by default, with the escalation reason on the summary line so the supervisor can
  see *why* it was escalated without opening it.
- Members are listed under the synthesis rather than replaced by it, and a `partial`
  deliberation says plainly that the readings are unreconciled and the disagreement is the
  supervisor's to resolve.
- The copy states outright that it does not change the score, the risk level, or the
  decision.

Verified in the browser with a seeded deliberation row (since escalation only fires during a
live verification run): section renders, expands, shows synthesis and both members, and sits
above Expert Decision. The seed row was deleted afterwards.

## Notes and remaining risks

- **Claim analysis does not escalate yet.** Only reference plausibility has the hook. The
  council module is caller-agnostic, so adding it is small, but it is not done.
- **The escalation path has never run live.** `_escalation_reason` and the hook in
  `verification.py` are covered by neither a unit test nor a real run - the UI was verified
  with a seeded row. A live run costs roughly 5 model calls per unsettled reference, so it
  was not spent here, but the trigger is unproven.
- **The escalation threshold is a guess informed by one draft's output.** 0.55 was chosen from
  observed 0.35–0.50 confidences; it should be revisited once there is real data on how often
  it fires.
- Cache rows are never expired. Fine while keyed on content, but the table grows without
  bound and nothing prunes it.
