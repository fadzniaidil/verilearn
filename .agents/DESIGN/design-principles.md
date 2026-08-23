# Design Principles

1. **Human judgement is the product.** Every screen frames automated output as evidence for a
   supervisor, never as a verdict. Copy never implies the AI has academic authority.
2. **Uncertainty is visible.** Unverified, conflicting, and low-confidence results get their
   own visual treatment. Never round uncertainty up to a clean status.
3. **Evidence adjacency.** A flagged citation or claim and its source metadata, verification
   result, rubric score, and confidence belong in one view - no navigation to correlate them.
4. **Density for supervisors, guidance for students.** Supervisor screens are scan-optimized
   tables and panels. Student screens explain the issue and the next revision action.
5. **Workflow before decoration.** Build the review path first; marketing surfaces and
   analytics dashboards come after the MVP loop works.
6. **Traceability on screen.** Show which thesis version an output belongs to. Versions are
   never overwritten, and the UI should make that obvious.
7. **No dead ends.** Every state - empty, loading, failed conversion, missing evidence -
   names what happened and what the user can do next.
