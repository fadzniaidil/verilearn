# Stage-by-Stage Flow Verification

Run date: 2026-09-17. Submission under test:
`363e936e-3eec-4614-aa82-be981d4d5d3f`, "Detecting Fabricated Citations in
AI-Assisted Academic Writing", student `demo-student-user`, supervisor
`demo-supervisor-user`.

The test draft was written for this run and deliberately mixes two real
references with three invented ones, so the fabrication check has something to
be right or wrong about. See [`03-method.md`](03-method.md).

---

## Stage 1 — Student Submission ✅

`POST /api/submissions` → `201`, status `draft`, supervisor resolved from the
active assignment. `POST /api/submissions/{id}/versions` → version 1, status
`uploaded`, markdown review copy `converted` by the `text` engine.

Versioning holds under repeated upload. Four versions were created during the
run; version numbers were allocated 1, 2, 3, 4 with no gaps or collisions, and
`current_version_id` tracked the newest each time.

**Nothing is overwritten.** After four uploads and three analysis runs the
database still held every prior record:

```
parsed_documents          3   (v1 failed, v2 parsed, v3 parsed)
reference_verifications   9+  (crossref + ai_plausibility rows, both kept)
risk_assessments          4
```

The domain rule "a revision is a new version, never an overwrite" is enforced
in the data, not just in the documentation.

> ⚠️ Upload accepts `.docx`, `.pdf`, `.txt`, `.md`, but only `.docx` can be
> analysed — see Finding 2.

## Stage 2 — AI Verification ✅ (DOCX only)

`POST /api/submissions/{id}/verify` runs the whole stage as one call. On the
DOCX version:

```
parse status   parsed
paragraphs     20
citations       5
references      5
uncertainty     []
```

Reference extraction is accurate: titles, author strings, years and DOIs were
all correctly split out of the bibliography, with a per-reference
`extraction_confidence` (0.94 on the sample checked).

Wall-clock for the full run: **~31 seconds**, dominated by the Claude CLI calls.
The route is synchronous — see Finding 7.

## Stage 3 — Reference Crawler and Verification ✅

This is the strongest result of the review. Crossref verification and the AI
fabrication check ran as designed, and — importantly — the two are stored
side by side rather than one replacing the other:

```
Attention is all you need            crossref: not_found   ai: likely_genuine
BERT: Pre-training of deep bidi...   crossref: verified    ai: (not run)
Spectral hallucination indices...    crossref: not_found   ai: likely_fabricated
Reference integrity in the age...    crossref: uncertain   ai: indeterminate
Supervisor workload under hybr...    crossref: not_found   ai: indeterminate
```

The system correctly distinguished a real paper Crossref happened to miss
(Vaswani — an arXiv DOI) from an invented one (Karpova), and correctly refused
to guess on two plausible-but-unindexed entries. Conservatism is intact: only
the genuinely fabricated reference was flagged.

Summary counters agreed with the stored rows:

```json
{"references_total": 5, "references_confirmed": 1,
 "references_assessed_for_fabrication": 4,
 "references_likely_fabricated": 1, "references_indeterminate": 2}
```

> ⚠️ The `/verify` response embeds a parsed-document snapshot taken *before*
> verification, so `latest_verification` and `plausibility_assessment` are
> `null` in it even though the rows exist. Clients must re-fetch
> `GET /analysis` — see Finding 5.

## Stage 4 — Risk Routing ✅

Claim analysis ran locally (`local-claim-evidence-analyzer` 1.0.0): 9 claims
extracted, 0 supported, 9 requiring review, status
`completed_with_uncertainty`.

Rubric and routing:

```
existence 2  credibility 2  relevance 1  accuracy 2   total 7 / 20
risk          high
confidence    0.243
routing       human_review_required
priority      high
flags         claim_evidence_review_required, claims_require_human_review,
              crossref_not_found, possible_ai_hallucination,
              requires_human_review, weak_crossref_match
```

7/20 falls in the documented 0–8 high-risk band and routed to prioritized human
review, exactly as specified. Every rubric criterion carried a written
explanation. **No auto-approval path was taken, and none should have been.**

An earlier run on the Markdown version exercised the degraded path correctly
too: with nothing parsed, scoring was skipped and the response still returned
`requires_human_review: true` with the note *"Some automated checks did not
complete, so this draft needs supervisor review regardless of the score
shown."* A check that did not run stays visible rather than passing as clean.

## Stage 5 — Human (Supervisor) Review ✅

`GET /api/review-queue` returned the item with risk, confidence, score and
reason together — enough to triage without opening it.

Comment enforcement works. `revision_required` with no comment:

```
422  "Comments are required for rejection or revision required decisions."
```

With a comment → `201`, `overrides_routing: false`, queue item moved to
`decided`, submission status to `revision_required`, and an
`expert_decision_recorded` audit event written against
`demo-supervisor-user`.

## Stage 6 — Student Reflection and Revision ✅ (with a caveat)

Feedback was generated automatically from the decision, and leads with the
right disclaimer:

> "Automated checks are used to support review and do not replace academic
> judgement."

Resubmission re-enters stage 1: uploading again produced version 3, then
version 4, each time setting status back to `uploaded` while leaving all prior
analysis intact.

The student UI renders the loop accurately — stage rail (`01 Submitted /
02 AI verification / 03 Supervisor review / 04 Revision`), round and revision
counts derived from the version and feedback ledgers, and the supervisor's
comment in full.

> ⚠️ The per-reference issue list shown to the student reports the Crossref
> outcome only, and picks it with a query that can return the AI row instead.
> The fabricated reference and the real one were described identically. This is
> the one place where stage 6 loses the signal stages 2–3 worked to produce —
> see Finding 4.

---

## Audit trail

Nineteen events were written across the run, covering upload, parse (including
`parse_failed`), Crossref verification, plausibility assessment, claim
analysis, risk routing, expert decision, and feedback creation. The chain of
custody from upload to decision is reconstructable.

Two limitations: every pipeline event has a `NULL` `actor_user_id` (Finding 6),
and all events written inside one transaction share a `now()` timestamp, so
order within a run is not recoverable from `created_at` alone. The second has a
direct consequence — see Finding 4.

## Backend test suite

```
148 passed in 22.12s
```
