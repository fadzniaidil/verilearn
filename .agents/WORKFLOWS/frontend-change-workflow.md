# Frontend Change Workflow

1. **Types and API wrapper first.** Add or update the typed fetch wrapper in `src/api/` and
   the matching definitions in `src/types/` against the real backend contract.
2. **Component or page.** Reuse existing components - especially `RiskBadge`, `Metric`, and
   the evidence panels - before writing new ones. Page-scoped panels live under the
   page's component folder.
3. **Implement all four states**: loading, empty, error, success. Show the version scope.
4. **Present uncertainty explicitly.** Low confidence and conflicting signals must be visible
   and distinct from clean results.
5. **Navigation.** A new screen needs a `navigation_items` row and an entry in the
   allow-listed page-key mapping. Database content selects a screen; it never supplies code.
6. **Styling.** Tailwind utilities and existing components. Do not extend `index.css`.
7. **Verify:** `npm run build` and `npm run lint`. There is no frontend test framework yet -
   exercise the change against a running backend.
8. Update the frontend section of `ARCHITECTURE.md` when a page or major component is added.
