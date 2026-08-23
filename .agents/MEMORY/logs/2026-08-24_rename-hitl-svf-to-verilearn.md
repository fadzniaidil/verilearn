# 2026-08-24 — Rename HITL-SVF to VERILEARN (AI Learning Cycle)

## What changed

Full project rename, including infrastructure identifiers, plus a documentation
re-frame around the six-stage AI Learning Cycle diagram.

### Naming map

| Before | After |
| --- | --- |
| `HITL-SVF` | `VERILEARN` |
| `hitl-svf` / `hitl_svf` / `hitlsvf` | `verilearn` |
| Postgres database `hitl_svf`, `hitl_svf_test` | `verilearn`, `verilearn_test` |
| Committed Postgres password default | removed — `POSTGRES_PASSWORD` is now required, see `.env.example` |
| Compose project `hitl-svf` | `verilearn` |
| Session cookie `hitl_svf_session` | `verilearn_session` |
| Logger prefix `hitl_svf.*` | `verilearn.*` |
| Backend package `hitl-svf-backend` | `verilearn-backend` |
| Frontend package `frontend` | `verilearn-frontend` |
| Demo accounts `@hitlsvf.edu.my` | `@verilearn.edu.my` |
| Unpaywall contact `agent@hitl-svf.org` | `agent@verilearn.org` |

The term "HITL" on its own (human-in-the-loop) is unchanged — it names a real
concept and a real layer, not the product.

### Changed files

- Mechanical rename across 51 files: `AGENTS.md`, `CLAUDE.md`, `ARCHITECTURE.md`,
  `MEMORY.md`, `docs/**`, `.agents/**`, `backend/**` (config, routes, services,
  schemas, tests, `pyproject.toml`, `uv.lock`, Dockerfile), `frontend/**`
  (components, pages, `index.css`, Dockerfile), `docker-compose.yml`,
  `.env.example`.
- `backend/app/db/migrations/026_verilearn_demo_email_domains.sql` — new. Moves
  seeded demo users off `@hitlsvf.edu.my`. Migrations 007/008/010 were left
  untouched (insert-only history), matching the precedent set by 010.
- `backend/app/schemas/email.py` — rewritten so both `@verilearn.test` and the
  legacy `@hitl-svf.test` demo sign-in aliases resolve to the seeded accounts.
- `frontend/index.html` — page title is now `VERILEARN — AI Learning Cycle`.
- `frontend/src/pages/LoginPage.tsx`, `AppFooter.tsx`, `ProjectLogo.tsx` —
  taglines re-framed around the learning cycle.
- Diagram images renamed out of their WhatsApp filenames:
  `docs/verilearn-ai-learning-cycle.jpeg` (new six-stage cycle) and
  `docs/verilearn-architecture-layers.jpeg` (existing seven-layer diagram).
  All references updated.

### Documentation re-frame

Added a "VERILEARN AI Learning Cycle" section to `docs/project-plan.md`,
`AGENTS.md`, and `CLAUDE.md`, and a "Cycle-to-Layer Map" table to
`ARCHITECTURE.md`. The six stages (Student Submission, AI Verification,
Reference Crawler and Verification, Risk Routing, Human Supervisor Review,
Student Reflection and Revision) are the product narrative; the seven
implementation layers remain the technical model. Layer 6 (Data Management and
Storage) underlies every stage rather than being a stage of its own.

## Data migration performed

The compose project name changed, which would otherwise orphan the old named
volumes. To avoid data loss:

1. `hitl-svf_postgres-data` and `hitl-svf_backend-storage` were copied into new
   `verilearn_*` volumes. The originals were left in place as a rollback.
2. Inside the copied cluster: `ALTER USER root WITH PASSWORD '<your POSTGRES_PASSWORD>'`
   (the password env var only applies at cluster init), then
   `ALTER DATABASE hitl_svf RENAME TO verilearn` and the same for `_test`.

## Notes and remaining risks

- `dblive-202608161422.sql` is a pre-rename database dump and was deliberately
  left untouched. Restoring it reintroduces `@hitlsvf.edu.my` demo emails;
  migration 026 corrects them on the next migrate run.
- Existing log files were not rewritten — they are historical records.
- This log originally quoted the literal local Postgres password; it was replaced
  with a placeholder before merge so no credential is committed.
- Anyone with an existing browser session is signed out once, because the
  session cookie name changed.
- The old `hitl-svf_*` docker volumes still exist. Remove them once the rename
  is confirmed good.
