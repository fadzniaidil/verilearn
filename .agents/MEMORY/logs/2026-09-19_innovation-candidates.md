# 2026-09-19 — Innovation candidates 2, 3 and 4

The three adopted-but-unbuilt items from
`docs/improvement/03-innovation-candidates.md`. Suite: **237 passed** (was 230).
Frontend build and lint clean. Candidates 1–5 have now all shipped; 6 stays
deferred and 7 stays rejected, both by design.

## Candidate 4 — Checks that did not run

`services/review/coverage.py` counts, per parsed document: references Crossref
checked, references it could not confirm, and how many of those carry **no
fabrication assessment at all or one that failed** (`ai_plausibility_unavailable`).
It also reports whether the AI provider is ready and whether the vault is
attached. Returned on every review detail as `check_coverage`.

`CheckCoverageBanner` states those on the review screen and **renders nothing
when every check ran** — a banner that is always present is one nobody reads.

The point: an unrun check must never read as a check that found nothing wrong.
That held in the database and was invisible where the judgement is made. Three
tests pin the distinction between "never assessed", "assessment failed", and
"assessed as genuinely uncertain".

## Candidate 3 — Reviewer triage order

`ReviewDetailPanel` orders references by what most needs a person: likely
fabricated → metadata conflict → unchecked → uncertain → confirmed. Bibliography
order is one click away, and every row shows its bibliography index so
re-ordering never loses the entry's place in the student's document.

**The list is no longer truncated.** It rendered `references.slice(0, 6)`, which
also silently capped how many per-reference verdicts a supervisor could record —
the limitation flagged in the P1 log. That cap is gone.

Verified live: the fabricated reference `[3]` sorts first, the verified one `[2]`
last.

## Candidate 2 — Defensible evidence packet

`services/review/evidence_packet.py`; `GET /api/submissions/{id}/evidence-packet`;
rendered by `EvidencePacketModal`.

Everything on record for the current version: metadata, references with Crossref
and fabrication results, the rubric with explanations and corrections, the risk
assessment with the threshold in force, decisions with per-reference verdicts,
and the audit trail.

- **Export of stored rows only.** Nothing recomputed — a packet that re-ran
  analysis would show a different answer from the one the decision was made on.
- **Absence is stated**, not filled in: "This version was never scored."
- **Audit trail ordered by `created_at` then `id`.** Events in one transaction
  share a timestamp, and without the tiebreak the same packet could list them
  differently on each export, which is not a record anyone can cite.

### A problem found while verifying in the browser

The header read "Version 4" while the decisions beneath it had judged version 2 —
decisions are submission-wide, the analysis is version-scoped. In an appeal that
is precisely the ambiguity that matters. Each decision now carries the version
number it judged (`PacketDecision`), and the header reads "Analysis below is for
version N". Confirmed live: header says version 4, decision says version 2.

## Verification

- `uv run pytest` → 237 passed (4 new). `npm run build`, `npm run lint` clean.
- Live: banner fires on the detached vault; triage order confirmed; packet opens
  and correctly reports v4 as never scored, never routed, never parsed, while
  listing the v2 decisions and their verdicts.

## Still open (not part of this work)

- **Three unfiltered "latest per reference" queries remain** — the same
  Finding-4 defect class, never swept for:
  `claims/analysis.py:80` (feeds rubric relevance), 
  `supervisors/evidence_workspace.py:103`, `second_brain/graph.py:117`.
  The evidence packet and coverage service deliberately use filtered queries, so
  they do not inherit it.
- No frontend test runner (a new dependency; maintainer's call).
- Finding 8: `/verify` is still a ~31s synchronous request.
