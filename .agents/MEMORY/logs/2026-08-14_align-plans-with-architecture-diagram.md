# 2026-08-14 — Align plan docs with the architecture diagram

Source: `docs/WhatsApp Image 2026-05-02 at 9.08.35 PM (1).jpeg`.

## Changed Files

- `docs/project-plan.md`
- `docs/development-plan.md`
- `docs/database-plan.md`

## What Changed

### project-plan.md

- Added the full framework title, the diagram's framework-purpose statement, and the
  hallucination-vs-inattention distinction; linked the diagram file.
- Added a Data Flow Key section covering the six diagram flows (primary, external API,
  auto-approval, risk/escalation, revision, feedback/learning loop) and the four component
  classes.
- Renamed section 2.4 to "AI Reference Crawler Module (Automated Reference Verification)",
  restated its four responsibilities as the diagram labels them, and replaced the
  single-source list with a source table (Crossref/DOI primary; Scopus, IEEE Xplore, Google
  Scholar optional; ACM Digital Library planned; arXiv/OpenAlex/Unpaywall supporting) plus
  crawler design rules.
- Renamed layer 3 to "Rubric Scoring Engine (AI Pre-Scoring)" and stated it is a pre-score,
  overridable, never the final mark.
- Relabeled the storage layer entry to "Reference Database (Crawled and Verified)".
- Made the learning loop's feedback targets explicit (crawler and rubric engine), with a
  guard that it must not widen autonomous approval.
- Renamed Phase 3 to "Reference Crawling and Verification" and added the multi-source and
  open-access tasks.

### development-plan.md

- Added the architecture reference and the diagram's component naming.
- Renamed Milestone 4 to cover the AI reference crawler, added a crawler source status table
  with the env-var gating for each optional source, and added tasks for graceful degradation
  and `source_db` recording.
- Added `reference_crawler_service` to the service boundaries.
- Mid/long-term improvements now name the diagram's source order, cross-source agreement
  scoring, and closing the feedback loop.

### database-plan.md

- Documented the previously undocumented `reference_crawler_papers` table (from migrations
  014/015) as the diagram's crawled-and-verified reference database, including columns,
  the DOI uniqueness constraint, indexes, and storage rules.
- Added the crawler relationship, added the table to MVP schema priorities and analytics
  sources, added `source_db` status values, and replaced the illustrative migration list
  with the 15 migrations actually present.

## Verification

- All three documents cross-checked against the diagram.
- Source status claims verified against the code rather than assumed:
  `backend/app/services/references/crawler_sources.py` (Crossref, arXiv, OpenAlex, Unpaywall,
  Scopus, IEEE Xplore, Google Scholar via SerpAPI) and
  `backend/app/db/migrations/014_reference_crawler_papers.sql`,
  `015_reference_crawler_open_access_metadata.sql` for the schema.
- Migration list matches `ls backend/app/db/migrations`.

## Notes / Risks

- ACM Digital Library appears in the diagram but has no open public API and is not
  implemented. Documented as planned rather than as a target with an assumed connector.
- Google Scholar likewise has no official API; documented as SerpAPI-backed with an explicit
  rule against direct scraping.
- No code changed; documentation only.
