# React Frontend Skill Notes

## Skills

- `vercel-react-best-practices`
- `vercel-composition-patterns`

## Source Repos

- `vercel-labs/agent-skills`

## Use For

- React component architecture.
- Avoiding data-fetching waterfalls.
- Reducing unnecessary re-renders.
- Keeping bundle size controlled.
- Choosing useful memoization instead of unnecessary `useMemo`, `useCallback`, or `React.memo`.
- Building flexible component APIs without boolean prop sprawl.
- Applying compound components, render props, and context patterns when they genuinely simplify the UI.

## VERILEARN Frontend Guidance

- Keep student upload and feedback flows simple.
- Keep supervisor review flows dense, scan-friendly, and easy to act on.
- Split components around real workflow boundaries: upload, submission status, review queue, review detail, decision form, feedback.
- Prefer explicit state handling for loading, empty, error, pending review, approved, rejected, and revision required.
- Avoid introducing complex composition patterns until repeated UI behavior proves they are useful.

