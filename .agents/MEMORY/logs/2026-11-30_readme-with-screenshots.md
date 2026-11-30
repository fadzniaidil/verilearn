# 2026-11-30 — README with screenshots

## Changed files
- `README.md` (new): project overview, AI Learning Cycle, architecture, rubric/routing, features, stack, setup, tests, docs index.
- `docs/screenshots/01-login.png` (new): sign-in screen captured from the local dev frontend.

## Verification
- Frontend started on :5173 and the login screen captured at 1440x900.

## Notes
- Workspace screenshots (student, supervisor review queue) were not captured: the backend failed to start because the local Postgres asks for a password and `.env` has no `DATABASE_URL`.

## Update (same day)
- Root cause: the EDB-installer PostgreSQL 16 (`/Library/PostgreSQL/16`) holds port 5432 and needs a password, so the Homebrew postgresql@16 (which has `verilearn`, trust auth for `root`) could not start.
- Started Homebrew postgresql@16 on port 5433 (`LC_ALL=en_US.UTF-8` required) and added `DATABASE_URL=postgresql://root@localhost:5433/verilearn` to `.env` (backup kept as `.env.bak.<ts>`).
- Added `docs/screenshots/02`–`05` (student workspace, review queue, case review, expert decision) and a Screenshots section in `README.md`. Data shown is pseudonymous demo data (Student S0x).
- The 5433 server was started by hand with pg_ctl and won't restart after a reboot.
