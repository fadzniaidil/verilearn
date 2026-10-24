# 2026-10-08 — AI crawl to Second Brain, stages 1 and 2 (find and approve)

## Decision
User agreed: VERILEARN stages approved PDFs plus a manifest; the vault's own `vault_manager.py`
imports them (stage 3, not done, lives in the second-brain repo). Per-paper supervisor approval;
journal articles first, theses deferred.

## Changed files
- Stage 1 (find): `services/references/submission_crawler.py` resolves a lawful PDF for each
  accepted candidate via `prefer_full_text_pdf`; a venue-check `found_in_issue` DOI becomes a
  candidate; new `identity_check` rejects title matches whose year (±1) or first author
  contradicts the citation. `services/references/crawler_sources.py`: `CoreService`
  (optional `CORE_API_KEY`), `citation_pdf_url` landing-page fallback for Unpaywall-confirmed OA
  works, `PdfLinkParser.citation_pdf_url`.
- Stage 2 (approve): migration `039_second_brain_staging.sql`; `services/second_brain/staging.py`;
  route `POST /api/submissions/{id}/references/{reference_id}/second-brain` in
  `api/routes/submissions.py`; `SecondBrainStagingDetail` and new recommendation fields in
  `schemas/review.py`; `services/review/queue.py` joins staging by DOI.
- Config: `SECOND_BRAIN_STAGING_DIR`, `CORE_API_KEY`, `CORE_BASE_URL` (`core/config.py`, `.env.example`).
- Frontend: `api/review.ts` (`stageForSecondBrain`, types), `ReviewDetailPanel.tsx`
  ("Add to Second Brain" control, rejection reason for year/author mismatch).
- Tests: `test_second_brain_staging.py` (new), `test_crawler_sources.py`, `test_route_authorization.py`.
- Docs: `ARCHITECTURE.md`, `CLAUDE.md` route table.

## Verification
- Backend suite run after all changes (see final count in session); new tests pass.
- Live: PLOS DOI 10.1371/journal.pone.0000308 → PDF found via citation_pdf_url, 91 KB `%PDF`
  downloaded; a closed JHEPM article → no PDF (correct).
- Live crawl of the demo "Detecting Fabricated Citations" draft: before the identity check,
  "Attention is all you need" matched a 2025 third-party repost (DOI 10.65215/2q58a426); after,
  it is rejected and the UI says "published 2025, not the cited year".
- The "Add to Second Brain" button itself was not clicked in the browser: no demo reference has
  a matched open-access candidate. Covered by service and route tests instead.

## Risks / notes
- Recall is still title-search bound: the real Vaswani 2017 record is not in the top results,
  and the citation's own DataCite DOI (10.48550/arXiv.1706.03762) is not yet used to resolve it.
- Stage 3 (vault import of staged files) is not built; staged files accumulate until it is.
