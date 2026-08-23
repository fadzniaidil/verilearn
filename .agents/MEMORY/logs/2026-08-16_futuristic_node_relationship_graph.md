# Futuristic node relationship graph

## Summary

Replaced the knowledge graph's lane-card representation with an interactive organic SVG node-link visualization inspired by force-directed research maps.

## Changed files

- `frontend/src/components/second-brain/ThesisKnowledgeGraphPanel.tsx`: clustered organic positioning, degree-scaled nodes, labeled directional edges, selectable nodes, keyboard controls, and review-state rings.
- `frontend/src/index.css`: light research-map canvas, colored relationship lines, circular nodes, responsive horizontal navigation, and selection treatment.

## Verification

- Frontend TypeScript production build passed.
- Frontend ESLint passed.

## Notes

- The graph uses native SVG and React, so no visualization dependency or backend API change was required.
