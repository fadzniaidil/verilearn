# .agents/ARCHITECTURE

Agent-facing architecture briefs, split by tier.

| File | Scope |
| --- | --- |
| `backend-architecture.md` | FastAPI service, layers 1-7, raw-SQL persistence, external crawler sources. |
| `frontend-architecture.md` | React + Vite SPA, shell, pages, API wrappers, state and UI rules. |

These are working briefs for agents. The repository-root `ARCHITECTURE.md` remains the
canonical as-built map; if these files disagree with it, the root file wins and these should
be corrected. `docs/project-plan.md` covers intent, `docs/database-plan.md` covers schema rules.
