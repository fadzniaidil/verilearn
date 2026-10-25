# 2026-10-08 — Crawler resolves the student's own DOI through doi.org

## Changed files
- `backend/app/services/references/crawler_sources.py`: `DoiRegistryService.resolve` (doi.org
  CSL-JSON content negotiation, any registry; 404 → `not_registered`), `_paper_from_csl`.
- `backend/app/services/references/submission_crawler.py`: `_resolve_cited_doi`; a resolved DOI
  that agrees on title (≥0.72), year (±1) and first author outranks the title search;
  `evidence_json.doi_resolution` stored for every reference with a DOI.
- `backend/app/schemas/review.py`, `backend/app/services/review/queue.py`: additive
  `doi_resolution` field.
- `frontend/src/api/review.ts`, `frontend/src/components/ReviewDetailPanel.tsx`:
  `DoiResolutionNote` (resolves to this work / not registered anywhere / belongs to a
  different record).
- Tests in `app/tests/test_crawler_sources.py`. `ARCHITECTURE.md` crawler section.

## Verification
- Live re-crawl of the "Detecting Fabricated Citations" demo draft: Vaswani 2017 now resolves
  via its DataCite DOI to the arXiv record with PDF; the two invented DOIs
  (10.1109/jcs.2021.9987654, 10.1000/ijts.2022.0501) report `not_registered`.
- Clicked "Add to Second Brain" on the Vaswani candidate in the local app: 2.2 MB `%PDF`,
  manifest, `second_brain_staging` row and `paper_staged_for_second_brain` audit event created
  in `backend/storage/second-brain-staging/`. That staged row is local demo data.
- Backend suite and frontend lint/tsc run after the change.

## Notes
- arXiv candidates carry no licence in the manifest (arXiv's default is a non-exclusive
  distribution licence, not CC); the vault import step should decide how to treat that.
