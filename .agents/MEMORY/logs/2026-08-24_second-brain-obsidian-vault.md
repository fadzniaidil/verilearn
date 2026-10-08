# 2026-08-24 — Second Brain moves from PostgreSQL to the Obsidian research vault

## Goal

Replace the database-backed research library with the Obsidian vault already built at
`research_project/second-brain`, read in place, with that repository's own CLI owning
ingestion and auditing.

Decisions taken by the user when asked: read the vault **in place** (not copied or
submoduled), and **retire the database research library fully** (not a fallback).

## Why it mattered

Claim-level AI review was producing nothing — `claim_evidence_results` held 0 AI
assessments across 7,746 rows. The cause was not a bug: `research_library_papers` was empty,
so no claim had grounding excerpts, so the AI was never called. The 132-file corpus at
`backend/second_brain_seed/paper_md` is a different, read-only corpus and never fed grounding.

The vault has what the database never did: 120 paper notes with DOIs and, through each
note's `source_md`, 11 MB of converted full text.

## What was built

`services/second_brain/vault.py` reads two layers — paper-note frontmatter for metadata
(title, authors, year, DOI, citation key, `review_status`, `evidence_strength`) and the
note's `source_md` for full-text excerpts, because most notes' synthesis sections are still
stubs while the source text is complete.

`services/claims/grounding.py` became a thin seam over it; callers now pass a reference DOI
instead of a database id. `graph.py` matches references to vault notes by normalized DOI.
A new `GET /api/research-library/vault` reports attachment status, and an admin panel shows
it, because a detached vault otherwise looks exactly like a submission with nothing wrong.

## Judgement calls worth recording

- **Bibliography filtering.** Reference lists share nearly every term with the claims citing
  them, so unfiltered they dominated retrieval and returned citation strings as "evidence".
  `_is_bibliography_like` rejects numbered entries, author-initial lists, multi-URL blocks,
  and paragraphs dense with parenthesised years. Confirmed against real queries before and
  after.
- **`source_md` is untrusted data.** It is authored frontmatter, so paths are resolved and
  refused if they escape the vault root or are symlinks.
- **Provenance travels with evidence.** Every excerpt carries `review_status` and
  `evidence_strength`. All 120 notes are currently `ai-generated` / `low`; grounding an AI
  hallucination check on AI-written notes is weaker than it looks, and the supervisor sees
  that rather than an excerpt that reads as authoritative.
- **DOI normalisation strips trailing punctuation.** A DOI lifted from prose ends with the
  sentence's full stop; treating `10.1000/example.` as a different work would break matching.

## Performance defect found and fixed

First implementation re-read and re-split all 11 MB of source text for *every* claim — for
a 374-claim thesis, gigabytes of I/O. Caching the files helped but was not enough, because
each paragraph was also re-tokenised per claim.

`_source_index` now parses paragraphs *and their term sets* once per file, cached on path
plus mtime, reducing a query to set intersections. Measured: 2.25 s cold to build the index,
then 50 ms per query — about 19 s for 374 claims, versus effectively unbounded before.
Keying on mtime means a paper edited by the vault's own tooling is picked up without a
restart.

## Retired

Migration `030_retire_database_research_library.sql` drops `research_library_papers`,
`research_library_sources`, `research_library_reference_links`, and
`research_library_content_versions`. All four were verified to hold **0 rows** before the
migration was written, so it destroys no data.

Removed with them: `services/second_brain/{research_library,content_ingestion}.py`, six admin
ingestion routes, five schema models, the admin ingestion UI and its API client, and two
tests covering the retired feature. `pyyaml` was promoted from a transitive dependency to a
declared one, since the vault reader now depends on it.

## Verification

- 147 backend tests pass; frontend build and lint clean.
- Vault reads live: 120 papers, 120 with source text, 63 with DOIs, 0 human-reviewed.
- Retrieval quality checked by hand: a MobileNets query returns the MobileNets abstract; a
  malware/transfer-learning query returns substantive prose about grayscale-image detection
  and ResNet-50 accuracy, not reference-list entries.
- New tests cover detached-vault reporting, frontmatter parsing, provenance on excerpts,
  bibliography rejection, DOI-match ranking, and path-escape refusal.

## Remaining risks

- Every vault note is unreviewed and low evidence strength. Grounded conclusions are
  provisional until the vault itself is audited by its own tooling.
- Retrieval is lexical term overlap, not embeddings, so paraphrased claims can miss.
- The vault is on a fixed local path. Anyone else running this repo needs their own
  `SECOND_BRAIN_VAULT_DIR`, or grounded checks report unverified.

---

## Follow-up: bounding the AI budget

With vault grounding in place, *every* claim matched — 374 of 374, where the database
library had matched none. That turned a strength into a problem: an unbounded run sent all
374 claims to the model as 15 CLI invocations, each reloading the CLI's full context. The
run took over 15 minutes, cost roughly $4, and one batch timing out marked the whole run
`ai_analysis_unavailable`.

Fixed by bounding and prioritising rather than by raising timeouts:

- `AI_CLAIM_MAX_CLAIMS` (default 60) caps assessments per run.
- `_prioritise_for_ai` sorts grounded claims by how much a second opinion would add —
  unsupported first, then internally contradictory, then the rest. It sorts rather than
  filters, so a small thesis still gets every claim assessed.
- Hitting the cap adds an `ai_assessment_capped` flag and keeps those claims review-worthy.
  A budget limit must never read as "these claims were fine" — the same reasoning applied
  to the reference cap, which previously went unreported.

Also added `logger.exception` to the claim analysis failure path. It had the same defect as
`verification_run.py` did: it recorded only `type(exc).__name__`, so a failure left nothing
diagnosable behind.

### Result

`POST /analyze-claims` on the 374-claim thesis:

| | Before | After |
| --- | --- | --- |
| Wall time | >900 s, client timed out | 172 s, HTTP 200 |
| Analyzer recorded | `local-claim-evidence-analyzer` | `hybrid-claim-evidence-analyzer` |
| Run flags | `ai_analysis_unavailable` | `ai_assessment_capped` (honest, expected) |
| AI assessments | 0 (before the vault: none at all) | 60 stored |

Of the 60: 3 flagged `possible_ai_hallucination`, 1 `possible_student_inattention`, 12
`uncertain`. Support statuses: 47 unverified, 6 supported, 5 partially supported, 2
unsupported. That is the product working as designed — flags routed to a supervisor, nothing
decided automatically.

### Note on flakiness

An earlier identical run failed one batch and degraded to `ai_analysis_unavailable`; the
next succeeded. The CLI call is not perfectly reliable at this batch size, and the
degradation path is correct when it happens — deterministic results survive and the run is
marked unavailable rather than clean. No retry was added; if this recurs often, retrying a
failed batch once is the obvious next step.
