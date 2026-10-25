# Remediation Plan

> **Status — 2026-09-17: P0–P3 are complete.** All four blocking items have shipped
> and are verified against the running stack. The anonymous probe table now
> returns 401 on every line. Backend suite: 186 passed (was 148; the new tests
> are `test_route_authorization.py` and `test_feedback_sources.py`).
>
> | Item | State |
> | --- | --- |
> | P0.1 Authorize every route | Done |
> | P0.2 Make upload formats honest | Done — capability route taken, not the narrowing one |
> | P0.3 Idempotent scoring, current version | Done |
> | P0.4 Feedback verification query | Done |
>
> | P1.1 `/verify` post-verification state | Done |
> | P1.2 Record who ran an analysis | Done |
> | P1.3 Per-reference verdict capture | Done — schema, API, and review UI |
>
> | P2.1 Agreement and calibration metrics | Done |
> | P2.2 Configurable thresholds + provenance | Done |
> | P2.3 Supervisor rubric override | Done |
>
> | P3.1 Cross-version inattention detection | Done |
>
> Suite: 230 passed. Every phase of this plan has shipped. See
> `.agents/MEMORY/logs/2026-09-17_p0-remediation.md` and
> `.agents/MEMORY/logs/2026-09-17_p1-remediation.md`, and
> `.agents/MEMORY/logs/2026-09-17_p2-remediation.md`, and
> `.agents/MEMORY/logs/2026-09-17_p3-remediation.md`.

The ten findings from [`docs/review/02-findings.md`](../review/02-findings.md),
sequenced into work. Each item states the change, the test that should exist
afterwards, and what "done" means.

Sizes are relative effort, not estimates: **S** = a focused change in one or
two files, **M** = a change plus a migration or a new test surface, **L** =
touches several services.

---

# P0 — Stop the leaks

Four items. Until these are done the system should not see a real student's
thesis.

## P0.1 — Authorize every route (Finding 1) · L

**Now.** One route of ~34 validates the session:
`GET /api/submissions/{id}/knowledge-graph`. Unauthenticated callers can read
analyses, the review queue, and student feedback, and can create submissions
and trigger scoring.

**Change.**

1. Apply `get_current_user` to every router. The dependency already exists and
   works — `app/api/routes/submissions.py` uses it correctly.
2. Derive resource scope from the principal, following
   `services/second_brain/access.py:can_view_thesis_graph` as the pattern:
   student-own, supervisor-assigned, examiner-routed.
3. Take the student id for `POST /api/submissions` from the session rather than
   the request body, so a caller cannot create a submission attributed to
   someone else.
4. Restrict decision recording to supervisors and explicitly authorized expert
   roles — `AGENTS.md` already requires this and the route does not enforce it.

**Sequencing note.** Do the scoping in the same change as the authentication.
Adding `get_current_user` alone makes routes require *a* session, not the
*right* session — a logged-in student could still read another student's
analysis by id.

**Test.** For each route: unauthenticated → 401; authenticated but unrelated →
404 (not 403, matching the knowledge-graph route's existing choice not to
confirm that an id exists); correct principal → 200.

**Done when** the probe table in
[`docs/review/02-findings.md`](../review/02-findings.md#1-almost-no-route-is-authorized--high)
returns 401 on every line.

## P0.2 — Make upload formats honest (Finding 2) · S now, M later

**Now.** `ALLOWED_THESIS_EXTENSIONS` accepts `.docx`, `.pdf`, `.txt`, `.md`
(`app/services/submissions.py:18`); the parser accepts DOCX only
(`app/services/parsing/documents.py:37`). Non-DOCX uploads are accepted, then
the chain silently no-ops.

**Change, in two steps — ship the first today.**

> **Shipped:** step 2, the capability route. The DOCX parser's paragraph
> extraction was already separable from its citation and bibliography
> extraction, so the second half was reusable as-is and narrowing the allow-list
> proved unnecessary.

1. **Honesty (S).** Narrow the allow-list to `.docx`, and update the upload
   control copy in the student UI, which currently reads "DOCX, PDF, TXT or
   Markdown · max 50 MB". A student who cannot upload a PDF is better served
   than one whose PDF is accepted and never checked.
2. **Capability (M).** Route non-DOCX through the Markdown conversion that
   already runs on upload (`markdown_status: converted` is produced for `.md`
   and `.txt` today) and give the parser a Markdown path. PDF stays behind the
   optional Docling extra; when Docling is absent, reject the upload at the
   door with a clear message rather than accepting it.

**Test.** One test per accepted extension asserting a parse status of `parsed`
with a non-zero reference count; one test asserting a rejected extension
returns 422 at upload and creates no version row.

**Done when** every format the UI offers produces a real analysis, or is no
longer offered.

## P0.3 — Make scoring idempotent per version (Findings 3 and 7) · M

**Now.** Two defects in one function. `POST /score` inserts a new rubric score,
risk assessment, and **pending queue item** on every call — one submission
accumulated four queue items, one already decided. And
`_latest_parsed_document()` (`app/services/scoring/routing.py:173-187`) selects
the latest parse for the *submission*, ignoring `current_version_id`, so after
a resubmission it re-scores the previous version without saying so.

**Change.**

1. Select the parsed document for `submissions.current_version_id`. If that
   version has no successful parse, raise a distinct error — mirror the
   existing `NoReferencesToScoreError` treatment, which already distinguishes
   "parsed but zero references" (409) from "no submission" (404). Silently
   scoring an older version is the behaviour to remove.
2. Make routing idempotent per thesis version: reuse the open queue item for
   that version instead of inserting a second one, and refuse — or explicitly
   supersede, with an audit event — when a decision already exists for it.

**Fix it in `scoring/routing.py`, not in the route.** `POST /verify` calls the
same function, so both entry points inherit the fix.

**Test.** Calling `score` twice on one version yields one queue item and one
risk assessment. Scoring after a resubmission either scores the new version or
raises — never silently scores the old one.

**Done when** a submission's queue-item count equals its distinct
human-review-routed version count.

## P0.4 — Fix the feedback verification query (Finding 4) · S

**Now.** `app/services/feedback/student.py:44-50` selects the latest
verification row per reference **without filtering `source`**. The Crossref and
AI rows are written in one transaction and share an identical `created_at`, so
which one the student sees is a coin flip. `_feedback_issues()` has no branch
for `likely_fabricated`, `likely_genuine`, or `indeterminate`. In the observed
run a fabricated reference and a real one were described to the student in
identical words.

**Change.**

1. Add `AND rv.source = 'crossref'` for the primary status. The correct form is
   already in the codebase, ten files away:
   `app/services/scoring/routing.py:216`.
2. Add `ORDER BY rv.created_at DESC, source` so a timestamp tie is never
   arbitrary.
3. Surface `plausibility_assessment` as its own labelled line, and give
   `_feedback_issues()` explicit branches for the three AI statuses. A
   reference the AI judged `likely_genuine` should not read as a problem just
   because Crossref could not confirm it.

**Test.** This is the important part: `test_feedback_generation.py` passes
today because it hands `_feedback_issues()` a hand-built dict and never
exercises the query that has the bug. Add a database-backed test that inserts
both a `crossref` and an `ai_plausibility` row **with the same timestamp** and
asserts which one reaches the student.

**Done when** the fabricated reference and the genuine one produce visibly
different feedback.

---

# P1 — Make the record trustworthy

## P1.1 — Return post-verification state from `/verify` (Finding 5) · S

Re-read the parsed document after the verification stages before building the
response, so `latest_verification` and `plausibility_assessment` are populated.
Today they are `null` while the response's own `summary` counts them — a client
that trusts the response shows a reviewer a draft with no evidence attached.

**Test.** `/verify`'s embedded references carry the same verification data as a
subsequent `GET /analysis`.

## P1.2 — Record who ran an analysis (Finding 6) · M

Every pipeline event (`parsed`, `verified_with_crossref`,
`assessed_reference_plausibility`, `claims_analyzed`, `risk_routed`) is written
with `actor_user_id = NULL`. During the review a verification run appeared in
the audit trail that could not be attributed to any call made — precisely
because the trail does not record who triggered it.

Thread the authenticated principal from P0.1 into the analysis services and
record it. **Do P0.1 first**; there is no principal to record until then.

Consider a distinct actor value for automated runs, so "the system ran this"
and "we did not record who ran this" stay distinguishable.

**Test.** Every audit row written during a verification run has a non-null
actor.

## P1.3 — Capture the supervisor's per-reference verdict · M

This is the highest-leverage item in the plan and the reason P2 is possible.
Rationale and schema sketch: [`02-capability-gaps.md`](02-capability-gaps.md),
Gap 1.

In short: the AI produces a verdict per reference; the human produces one
verdict per submission. Nothing records *which* AI flags the expert agreed
with. Add that record, folded into the review screen the supervisor already
reads, and four currently-uncomputable success metrics become computable.

---

# P2 — Make the claims measurable

Depends on P1.3. See [`02-capability-gaps.md`](02-capability-gaps.md) Gaps 2
and 3 for the full argument.

- **P2.1** Agreement and calibration metrics on the supervisor dashboard.
- **P2.2** Make `HIGH_CONFIDENCE_THRESHOLD = 0.82`
  (`app/services/scoring/routing.py:16`) and the `0.85` coverage constant
  (`:376`) configurable, and record the threshold that produced each routing
  decision so an audit can reconstruct why a draft routed the way it did.
- **P2.3** Supervisor rubric-score override. `expert_decisions` records
  `decision_type`, `comments`, and a derived `overrides_routing`; there is no
  way for a supervisor to correct a wrong rubric score. It is listed as a
  near-term item in `docs/development-plan.md` and is not implemented.

---

# P3 — Close the mission gap

- **P3.1** Cross-version inattention detection. The project's title promises
  "AI hallucination **vs** student inattention"; inattention currently exists
  only as an enum value in the optional LLM claim assessment
  (`app/services/claims/ai_provider.py:24`). No code compares one version to
  another. See [`02-capability-gaps.md`](02-capability-gaps.md), Gap 4.

---

# Ongoing

## Testing · M

148 backend tests pass, and a High-severity defect still shipped, because the
suite tests pure functions and not the queries that feed them
(`test_feedback_generation.py` is the worked example — see P0.4).

- ~~Add database-backed tests for every "latest per reference" query.~~ **Done
  2026-09-19.** Fixing only the instance review Finding 4 named left three more
  live — `claims/analysis.py` (which reached rubric relevance scoring),
  `supervisors/evidence_workspace.py`, and `second_brain/graph.py`. All three are
  fixed and `test_verification_source_isolation.py` now covers the pattern.
- ~~Add a route-level authorization matrix test (P0.1)~~ **Done** —
  `test_route_authorization.py`. Kept here for history: — it is the cheapest
  protection against this class of regression returning.
- The frontend has no test runner at all (`package.json` has `dev`, `build`,
  `lint`, `preview`). `lib/submissionFlow.ts` derives cycle stage, revision
  counts, and review rounds from raw records and is pure, well-isolated logic —
  it is the natural first thing to test if a runner is added. Note that adding
  one means a new dependency; that is a decision for the maintainer, not an
  assumption this plan makes.

## Lower priority

- ~~**Finding 8** — `/verify` is a ~31s synchronous request.~~ **Done
  2026-10-08.** Upload now runs verification as a background task with a
  per-version `verification_state`. The manual `/verify` route stays synchronous.
- ~~**Finding 9**~~ — withdrawn; the full exception was already logged.
- **Finding 10** — StrictMode duplicate requests in dev. No action.
- ~~**Documentation drift**~~ — table count and list in `ARCHITECTURE.md`
  corrected 2026-10-08 (28 live tables plus `schema_migrations`).
