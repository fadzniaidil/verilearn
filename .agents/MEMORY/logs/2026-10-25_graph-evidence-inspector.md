# Graph evidence inspector — 2026-10-25

## Changed files

- `frontend/src/components/second-brain/ThesisKnowledgeGraphPanel.tsx`: replaced the selected node's raw metadata list with a review note, concise metadata, and relationships named by their connected evidence. Record IDs remain available under technical details.
- `frontend/src/workspace.css`: added responsive styling for the selected evidence panel.
- `ARCHITECTURE.md`: documented the presentation change.

## Verification

- `cd frontend && npm run build && npm run lint` passed.
- Inspected the selected Crossref verification node in the local browser.

## Notes

- Graph data, API shapes, and review routing were unchanged.
