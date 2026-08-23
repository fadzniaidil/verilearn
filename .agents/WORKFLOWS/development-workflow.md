# Development Workflow

1. **Read first.** `ARCHITECTURE.md` for what exists, `AGENTS.md` for the governing rules,
   then the specific plan doc if scope is changing.
2. **Locate the layer.** Decide which of the seven layers the change belongs to and which
   existing module owns it. Match the existing pattern rather than introducing a new one.
3. **Check the domain rules** that constrain the change: versions are never overwritten,
   analysis traces to one version, uncertainty routes to a human, no autonomous final
   academic judgement.
4. **Implement** in the smallest coherent slice. Keep parsing, verification, scoring,
   routing, and review separate.
5. **Test.** `uv run pytest` for backend, `npm run build && npm run lint` for frontend. Add
   tests around scoring, routing, parsing edge cases, and decision persistence.
6. **Update documentation in the same change.** New route, table, service module, or page -
   or a deferred module becoming real - means `ARCHITECTURE.md` is updated now, not later.
7. **Log it.** Add `.agents/MEMORY/logs/<YYYY-MM-DD>_<changes>.md`. Logs are insert-only; never edit an
   existing entry.
8. **Record durable decisions** in `MEMORY.md` and, when they affect future agent sessions,
   in `.agents/MEMORY/`.
