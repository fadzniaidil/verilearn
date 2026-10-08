# 2026-09-19 — Sweeping the unfiltered verification queries

Review Finding 4 named one place where a "latest verification per reference"
lookup returned an arbitrary source. Fixing only the named instance left three
more live. This sweeps the pattern. Suite: **246 passed** (was 237).

## The defect class

Crossref and the fabrication check answer different questions and are written in
the same transaction, so their rows share a `created_at` to the microsecond. A
query ordering by timestamp alone returns an arbitrary one of the two, and the
same submission can describe itself differently on consecutive reads.

## The three that were still live

**`claims/analysis.py`** — the one that reached scoring. `_reference_evidence`
branches on `verified` and `conflict`, both Crossref outcomes; an
`ai_plausibility` row matches neither, so reading it silently downgraded a
verified reference to "unverified". Rubric **relevance** reads claim analysis, so
the wrong row changed the score. Now filtered to `crossref` with an `id` tiebreak.

**`supervisors/evidence_workspace.py`** — the supervisor's `verification_status`
could be either source. Now Crossref, with a new `plausibility_status` field
beside it: a source Crossref cannot confirm is not thereby fabricated, and a
supervisor needs both answers to tell those cases apart.

**`second_brain/graph.py`** — the node label already names its source, so the
graph intends to show which check spoke. Picking "the latest" returned one
arbitrarily and dropped the other from the graph entirely. Now `DISTINCT ON
(source)`: one verification node per source, one reference node per reference.

That last change made the lateral return several rows per reference, which would
have duplicated the reference node and its `lists_reference` edge. The loop now
emits the reference once (`emitted_references`), and `verification_review` is
derived from the **Crossref** row specifically — deriving it from whichever row
arrived would have made "needs review" depend on the fabrication check having
run, which is unrelated to whether a source is indexed.

## Tests, and three attempts to make them real

`app/tests/test_verification_source_isolation.py` covers the **pattern**: both
rows written with an identical timestamp, in both insertion orders, plus a case
where the AI row is strictly newer (what a re-run produces).

Three things went wrong on the way, each caught by checking the tests fail
without the fix:

1. **A tie is not enough.** With equal timestamps the physical row order decides,
   and it happened to favour Crossref, so the claims test passed against the bug.
   The strictly-newer case is what discriminates.
2. **The claims assertion was vacuous.** The seeded text produced no claims, so
   the assertion ran over an empty list and passed. It now asserts claims exist
   first, and the seed carries `authors_text` and `publication_year` so the
   citation actually aligns.
3. **The workspace test restated the query instead of calling the service** — it
   proved only that the test and the code agreed. It now calls
   `get_evidence_workspace`, and fails without the fix.

Final check: reintroducing each original query fails its tests; restoring passes.

## Verification

- `uv run pytest` → 246 passed. `npm run build`, `npm run lint` clean.
- A console error seen during browser checks turned out to be a **stale buffer
  entry** from before the `PacketDecision` fix earlier the same day; a fresh tab
  running the whole supervisor flow logs nothing. Confirmed rather than assumed.
- The knowledge-graph route could not be exercised live on the review submission
  because its current version (v4) was never parsed — a correct 404, not a
  regression. The graph fix is covered by tests in all three hazard cases.

## Still open

- No frontend test runner (a new dependency; maintainer's call).
- Finding 8: `/verify` is still a ~31s synchronous request.
