# PDF Downloads Full Paper Focus

Date: 2026-06-07

## Changed Files

- `docs/crawler-routes-plan.md`
- `docs/project-plan.md`
- `backend/README.md`

## Summary

- Clarified that `POST /api/crawler/pdf-downloads` is for full paper PDF downloads only.
- Documented that abstract pages, DOI landing pages, metadata pages, and publisher landing pages are resolver inputs, not successful download outputs.
- Clarified that arXiv abstract URLs are acceptable only when converted to full `/pdf/...` paper URLs.

## Verification

- Documentation-only change; no tests run.

## Notes

- The current downloader already rejects HTML-only responses as failed downloads.
