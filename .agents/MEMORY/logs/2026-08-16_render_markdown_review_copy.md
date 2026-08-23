# Render Markdown review copies

## Summary

Changed Markdown review modals from raw source code to a formatted document view.

## Changed files

- `frontend/src/App.tsx`: uses the shared rendered-document component.
- `frontend/src/components/MarkdownDocument.tsx`: renders GitHub-flavored Markdown, KaTeX equations, and strict-mode Mermaid diagrams with source fallback.
- `frontend/src/index.css`: styles headings, prose, lists, tables, links, blockquotes, images, and code blocks for reading.
- `frontend/package.json` and `frontend/package-lock.json`: add Markdown, math, KaTeX, and Mermaid rendering dependencies.

## Safety

Raw HTML is not enabled, so thesis content is rendered as text rather than executable markup.

## Verification

- Frontend ESLint passed.
- TypeScript and Vite production build passed.
