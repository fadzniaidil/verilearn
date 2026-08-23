# Research papers page

## Changed

- Imported all 132 Markdown papers from the supplied `paper_md` tree into `backend/second_brain_seed/paper_md`, preserving their folders and duplicate filenames.
- Added authenticated admin/supervisor catalogue and plain-text content endpoints under `/api/research-library/markdown-papers`.
- Added the dedicated `/research-papers` frontend page with automatic loading, search, year filtering, counts, and a safe read-only paper viewer.
- Added navigation migration `023_research_papers_navigation.sql` and the `research_library:view` permission for admin and supervisor roles.
- Kept the immutable corpus outside runtime storage so Docker's persistent `/app/storage` volume cannot hide it.

## Verification

- Confirmed the repository corpus contains exactly 132 Markdown files with 132 stable IDs.
- Frontend production build passed.
- Backend health and corpus tests passed.

## Notes

- Paper Markdown is treated as untrusted content and displayed as escaped plain text; raw HTML and remote resources are not rendered.
- Students and examiners are denied by the backend role check.
