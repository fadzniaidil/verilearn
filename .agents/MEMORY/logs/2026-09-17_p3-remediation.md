# 2026-09-17 — P3: cross-version inattention detection

P3 of `docs/improvement/01-remediation-plan.md`, closing capability gap 4 — the
half of the framework's stated purpose that had no implementation. Suite:
**230 passed** (was 213). Frontend build and lint clean.

## What shipped

`app/services/versions/` — two modules, no tables.

**`matching.py`** pairs a reference across an edit, strongest evidence first:
DOI, then title and year, then title alone. Titles under four words are refused
as too collision-prone ("Review" is not an identifier). Each pair carries the
`match_basis` it was matched on so a weak match can be discounted. Unmatched
references are reported as removed/added, never guessed at.

**`comparison.py`** classifies every reference between the two most recently
analysed versions: `resolved`, `persisting`, `newly_flagged`, `unchanged_clear`,
`removed`, `added_flagged`, `added_clear`.

Route: `GET /api/submissions/{id}/version-comparison`, view-scoped.
UI: `VersionComparisonPanel`, on the student workspace and the supervisor review.

## The definition that makes it inattention

A persisting issue counts as inattention only when it was **flagged on the
earlier version, covered by feedback the student received between the two
uploads, and still flagged now**. All three are stored records, so the signal is
auditable rather than model-inferred.

`persisting_after_feedback_count` is zero when no feedback reached the student,
however many issues persisted — they cannot have ignored advice they were never
given. `persisting_count` still reports them, so nothing is hidden; only the
attribution is withheld. There is a test for exactly this boundary.

## Two constraints held throughout

- **Nothing is stored.** Derived on read, for the same reason
  `lib/submissionFlow.ts` stores nothing: an `inattention_score` column would be
  a second copy of a truth that already exists and would drift from it.
- **Observation, never accusation.** "Flagged in v2 and unchanged in v3" is
  something a supervisor can interpret. "You ignored this" is a judgement the
  system is not entitled to make, and nothing here produces it. The student sees
  the same comparison, framed as their own progress.

## Two bugs the work surfaced

1. **`normalize_doi` missed `http://dx.doi.org/`.** Caught by a parametrised
   test over the DOI shapes students actually paste. Fixed generically — a DOI
   always begins at `10.`, so anything before it is a resolver — rather than
   adding another literal to a list that had already proved incomplete.
2. **A React effect could show the wrong thesis's comparison.** The lint rule
   objected to a synchronous setState in an effect; fixing it properly meant
   adding a `cancelled` guard, which also closes a real race: switching
   submissions quickly started two requests and the slower one could land last.

## Verification

- `uv run pytest` → 230 passed (17 new). `npm run build`, `npm run lint` clean.
- Live, on the review submission where the student resubmitted an identical
  draft after receiving feedback:

```
feedback between versions: True
resolved 0 | persisting 4 | new 0
INATTENTION SIGNAL (persisting after feedback): 4

  persisting       doi             Attention is all you need
  unchanged_clear  doi             BERT: Pre-training of deep bidirectional...
  persisting       doi             Spectral hallucination indices...
  persisting       doi             Supervisor workload under hybrid...
  persisting       title_and_year  Reference integrity in the age of...
```

The no-DOI entry matched on the weaker `title_and_year` basis and is labelled as
such in the UI. The student screen reads: "4 issues raised in your last round are
still flagged in this version."

## Remaining risk / notes

- Compares only the **two most recently analysed versions**, not the full
  history. An issue that disappears in v3 and returns in v4 reads as newly
  flagged.
- Matching uses reference metadata only. A student who retypes an entry with no
  DOI and a reworded title shows as removed plus added, not persisting — the
  conservative direction, but it understates persistence.
- `feedback_delivered_between` uses `student_feedback.created_at` between the two
  upload timestamps. Feedback delivered before the earlier upload, and never
  repeated, is not counted.
- Claims are not compared across versions, only references.
