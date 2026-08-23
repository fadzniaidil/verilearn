# 2026-08-14 — Add CLAUDE.md

## Changed Files

- `CLAUDE.md` (new)

## What Changed

Added a root `CLAUDE.md` derived from `AGENTS.md` so Claude Code loads project
instructions automatically. It mirrors the mission, repository shape,
technology constraints, product layers, MVP priority, domain rules, shared
vocabulary, rubric/routing bands, API direction, engineering/frontend guidance,
and documentation expectations, and adds a Commands section with the local
backend (`uv sync`, migrate, uvicorn, pytest) and frontend (`npm run dev`,
`build`, `lint`) workflows plus the default `DATABASE_URL` and the optional
Docling extra.

`AGENTS.md` and `docs/project-plan.md` remain the source of truth; `CLAUDE.md`
states this explicitly and instructs that it be updated whenever `AGENTS.md`
changes.

## Verification

- Confirmed no pre-existing `CLAUDE.md` anywhere in the tree before creating it.
- Content cross-checked against `AGENTS.md` and `backend/README.md`.
- Commands are the ones already documented in `backend/README.md` and
  `frontend/package.json`; the uvicorn and Vite dev servers were started and
  verified healthy in this session (`/api/health` ok, Vite on :5173).

## Notes / Risks

- Duplicated guidance can drift from `AGENTS.md`. Mitigated by naming
  `AGENTS.md` as authoritative and requiring paired updates.
