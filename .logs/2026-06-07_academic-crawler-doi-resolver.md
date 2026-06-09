# 2026-06-07 Academic Crawler DOI Resolver

## Changed Files

- `backend/app/api/routes/crawler.py`
- `backend/app/services/references/academic_crawler.py`
- `backend/app/tests/test_submissions.py`
- `backend/README.md`
- `docs/project-plan.md`
- `docs/development-plan.md`
- `MEMORY.md`

## Summary

- Reviewed the pasted standalone crawler route proposal.
- Added the safe DOI resolution part as `GET /api/crawler/academic-works/doi`.
- The endpoint resolves one academic work by DOI through Crossref and returns the same `AcademicWork` metadata shape as the list endpoint.
- Kept the unsafe/inauditable parts out of the backend: placeholder PDF generation, unrestricted local download storage, and paywall-bypass style behavior.

## Verification

- Added a regression test for DOI resolution through the academic crawler.

## Risks and Notes

- Crossref is still the only enabled academic database for the MVP.
- Downloading PDFs should remain limited to open URLs exposed by approved academic APIs.
