# Findings

> **Status — 2026-10-08.** Findings 1–8 are fixed: 1, 2, 3, 4 and 7 on
> 2026-09-17, 5 and 6 through remediation P1.1 and P1.2, and 8 by running
> verification as a background task on upload (see Finding 8). Finding 9 was
> overstated and is withdrawn. Finding 10 is dev-only and needs no action. See
> `docs/improvement/01-remediation-plan.md`.

Ordered by severity. Each finding states what was observed, how to reproduce
it, and why it matters for a framework whose purpose is academic integrity.

Severity is about this project's own stated goals, not generic best practice:
anything that lets an AI result reach a student unreviewed, or lets thesis
content reach the wrong person, ranks above everything else.

---

## 1. Almost no route is authorized — High

**Observed.** Of roughly 34 routes, only `GET /api/submissions/{id}/knowledge-graph`
validates the signed session. Unauthenticated probes, no cookie:

```
GET  /api/submissions/{id}/analysis          -> 200
GET  /api/submissions/{id}                   -> 200
GET  /api/review-queue                       -> 200
GET  /api/students/{id}/feedback             -> 200
GET  /api/supervisors/{id}/dashboard         -> 200
POST /api/submissions/{id}/score             -> 200
GET  /api/submissions/{id}/knowledge-graph   -> 401   <- the only one
```

`POST /api/submissions` also succeeded with no cookie at all, creating a real
submission row attributed to `demo-student-user`.

**Why it matters.** A student's thesis analysis, their supervisor's queue, and
their feedback are all readable by anyone who knows or guesses an id. Writes
are worse: an unauthenticated caller can create submissions and trigger
scoring, which as Finding 3 shows also injects items into a supervisor's review
queue. `ARCHITECTURE.md` acknowledges this ("most pre-existing backend routes
still need equivalent authenticated-principal authorization") — this review
quantifies it as 1 route of ~34, and confirms it includes write paths, not just
reads.

**Fix direction.** The dependency already exists and works. Apply
`get_current_user` across the routers and derive resource scope from the
principal, following the knowledge-graph route as the pattern.

---

## 2. Three of four accepted upload formats cannot be analysed — High

**Observed.** `ALLOWED_THESIS_EXTENSIONS = {".docx", ".pdf", ".txt", ".md"}`
(`app/services/submissions.py:18`), but the parser rejects everything that is
not DOCX (`app/services/parsing/documents.py:37`). A Markdown upload was
accepted, converted, and stored — then:

```json
{"status": "failed", "paragraph_count": 0, "citation_count": 0,
 "reference_count": 0,
 "uncertainty_flags": ["unsupported_document_format",
                       "docx_required_for_mvp_parser"]}
```

The whole chain no-ops from there: zero references, no verification, no claim
analysis, no score. The student-facing upload control says *"DOCX, PDF, TXT or
Markdown · max 50 MB"*.

**Why it matters.** A student uploads a PDF, sees it accepted, and gets a draft
that has been verified in name only. The run does fail safe — it returns
`requires_human_review: true` and says checks did not complete — but the
invitation to upload a format that cannot be processed is the defect.

**Fix direction.** Either narrow the upload allow-list and the UI copy to DOCX,
or route non-DOCX through the existing Markdown conversion into the parser.
The second is the better end state; the first is a one-line honesty fix that
could ship today.

---

## 3. `POST /score` is not idempotent and duplicates review queue items — High

**Observed.** Every call writes a new rubric score, a new risk assessment, and
a new **pending** review queue item. Over the run, one submission accumulated:

```
review_queue_items   4    (1 decided, 3 pending)
risk_assessments     4    (two of them for the same thesis version)
```

Two risk assessments were written for thesis version `bf0418ad…` — one of which
had already been reviewed and decided.

**Why it matters.** A supervisor's queue is the scarce resource in this
framework. Repeated scoring silently refills it with duplicates of work already
done, including drafts the supervisor has already ruled on. Combined with
Finding 1, an unauthenticated caller can do this.

**Fix direction.** Make scoring idempotent per thesis version — reuse the open
queue item for a version instead of inserting, and refuse or supersede when a
decision already exists for that version.

---

## 4. Student feedback can show the wrong verification row, and never shows the AI verdict — High

**Observed.** Two defects in one query. `app/services/feedback/student.py:44-50`
selects the latest verification per reference **without filtering `source`**:

```sql
LEFT JOIN LATERAL (
  SELECT * FROM reference_verifications rv
  WHERE rv.reference_id = dr.id
  ORDER BY rv.created_at DESC LIMIT 1
) rv ON TRUE
```

The scoring service does the same lookup correctly, with
`AND rv.source = 'crossref'` (`app/services/scoring/routing.py:216`).

Worse, the Crossref and AI rows are written in the same transaction and
therefore carry an **identical** `created_at`:

```
2b26bb4e… | ai_plausibility | likely_fabricated | 05:47:00.403111
2b26bb4e… | crossref        | not_found         | 05:47:00.403111
```

With no tiebreak, which row the student sees is non-deterministic. And
`_feedback_issues()` has no branch for `likely_fabricated`, `likely_genuine` or
`indeterminate`, so an AI row falls through to generic wording — while a
reference the AI judged *genuine* still produces an issue, because its status
is not `verified`.

In the observed output, the fabricated Karpova reference and the genuine
Vaswani reference were reported to the student with identical text: *"The
reference could not be matched in Crossref during review."*

**Why it matters.** `ARCHITECTURE.md` warns about exactly this: "a single
'latest per reference' query would let the newer AI row hide the Crossref
evidence." The warning was applied to scoring and missed in feedback. The
result is that the single most valuable output of stage 3 — *this one looks
fabricated, that one is probably real* — never reaches the student, and the
student is asked to defend a real citation on the same terms as an invented
one.

**Fix direction.** Filter `source = 'crossref'` for the primary status, surface
`plausibility_assessment` as a separate, clearly-labelled line, and add an
explicit tiebreak (`ORDER BY created_at DESC, source`) so ties are never
arbitrary.

---

## 5. `/verify` returns a pre-verification snapshot — Medium

**Observed.** The `parsed_document` embedded in the `POST /verify` response has
`latest_verification: null` and `plausibility_assessment: null` on every
reference, even though the rows were written and the response's own `summary`
counts them. `GET /api/submissions/{id}/analysis` returns the populated
records.

**Why it matters.** The natural client reading — use what the verify call
returned — shows a reviewer a draft with no verification evidence attached. It
is a correctness trap in the response shape, not in the data.

**Fix direction.** Re-read the parsed document after the verification stages
before building the response.

---

## 6. Pipeline audit events have no actor — Medium

**Observed.** Every analysis event (`parsed`, `verified_with_crossref`,
`assessed_reference_plausibility`, `claims_analyzed`, `risk_routed`) is written
with `actor_user_id = NULL`. Only `created`, `uploaded`, and
`expert_decision_recorded` carry an actor.

During this review a verification run appeared in the audit trail at
`05:50:28` that could not be attributed to any call made — precisely because
the trail does not record who triggered it.

**Why it matters.** "Audit every meaningful action" is a cross-cutting rule of
this project, and an audit trail that cannot answer *who ran this analysis* is
half a trail. It also interacts with Finding 1: unauthenticated writes are
indistinguishable from legitimate ones after the fact.

**Fix direction.** Thread the authenticated principal through the analysis
services and record it. This becomes straightforward once Finding 1 is fixed.

---

## 7. Scoring targets the latest parsed document, not the current version — Medium

**Observed.** `_latest_parsed_document()`
(`app/services/scoring/routing.py:173-187`) selects the most recent
`parsed_documents` row for the submission, with no reference to
`submissions.current_version_id`. After a resubmission, calling `POST /score`
re-scored and re-queued the **previous** version's parse, with no flag saying
the current version was never analysed.

**Why it matters.** A supervisor can be shown a risk assessment for a draft the
student has already replaced, labelled as the submission's current standing.

**Fix direction.** Score the current version's parsed document; if it has none,
fail with a clear error rather than silently falling back to an older version.

---

## 8. Verification is a ~31 second synchronous request — Medium

**Observed.** `POST /verify` took 30.8s wall-clock on a five-reference, 20
paragraph draft, most of it in Claude CLI subprocess calls.

**Why it matters.** It works, but it scales with reference count and will meet
proxy and browser timeouts on a real thesis with a hundred-entry bibliography.
The CLI provider also reloads full context per call, which
`ARCHITECTURE.md` already notes costs materially more per assessment.

**Fix direction.** Out of scope for the MVP, but the route wants to become a
job with a polled status before real theses go through it.

**Resolved (2026-10-08).** Uploading a version now schedules the full run as a
background task (`services/auto_verification.py`) and returns at once; the
version's `verification_state` (`queued`, `running`, `complete`, `failed`) is the
polled status. The manual `POST /verify` route is still synchronous, for
re-running a check on demand.

---

## 9. Claim-analysis errors are flattened to a class name — Low

**Observed.** On the Markdown path the response carried:

```
"Claim analysis could not run (KeyError)."
```

with `stages_failed: ["claim_analysis"]`.

**Correction (2026-09-17).** This finding was overstated. `_record_failure`
(`app/services/verification_run.py:38`) already calls `logger.exception`, so the
full traceback does reach the server log — confirmed in the running backend's
output, which showed the exact file and line. Only the user-facing note is
minimal, and deliberately so. **No action needed.**

---

## 10. Duplicate requests on every page load (dev only) — Low

**Observed.** Each frontend load issues two `POST /api/auth/login` calls and
repeated `GET /api/health` polls — React StrictMode's double-invoked effects in
development.

**Why it matters.** Harmless in dev and absent from production builds. Noted so
it is not mistaken for a bug when reading the network log.

---

## Not defects

Checked, behaved correctly, recorded here so they are not re-investigated:

- Crossref failing to confirm a real paper does **not** produce a fabrication
  flag (Vaswani → `likely_genuine`).
- Unindexed references get `indeterminate`, not a guess.
- Comments are enforced for `reject` and `revision_required` (422).
- Prior analyses survive resubmission; nothing is overwritten.
- A failed parse still forces `requires_human_review: true`.
- Login rejects a wrong password.
- Scoring's Crossref lookup correctly filters by `source`.
