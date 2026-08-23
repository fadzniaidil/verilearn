# 2026-08-14 — Containerize the project

## Changed Files

- `docker-compose.yml` (new)
- `backend/Dockerfile` (new)
- `backend/.dockerignore` (new)
- `frontend/Dockerfile` (new)
- `frontend/nginx.conf` (new)
- `frontend/.dockerignore` (new)
- `.dockerignore` (new, repository root)
- `.env.example` (new)
- `frontend/vite.config.ts`
- `backend/app/tests/test_submissions.py`

## What Changed

Full local stack: PostgreSQL 17 + FastAPI backend + React frontend.

```bash
docker compose up --build                  # dev, hot reload on both tiers
docker compose --profile prod up --build   # prod-style SPA behind nginx
```

- **backend/Dockerfile** — `python:3.12-slim` (matches `.python-version`), `uv sync
  --frozen`. Two targets: `dev` (dev deps + `--reload`) and `prod` (`--no-dev`, non-root
  user, no reload). Docling is deliberately excluded: it pulls Torch, is large and
  platform-sensitive, and is already optional for API startup.
- **frontend/Dockerfile** — `node:26-alpine` (matches `.nvmrc`). Targets `dev` (Vite with
  `--host`) and `prod` (static build served by nginx).
- **docker-compose.yml** — healthchecked `db` that `backend` waits on via
  `condition: service_healthy`, so the app never races an unready database. Named volumes
  for Postgres data and backend storage. `frontend-prod` sits behind a `prod` profile so
  it does not start by default.
- **frontend/nginx.conf** — SPA fallback to `index.html`, `/api/` proxied to the backend,
  with `client_max_body_size 64m` for thesis uploads and 300s proxy timeouts for analysis
  and crawler calls that hit external APIs.

### Two code changes were required, not cosmetic

1. **`frontend/vite.config.ts`** — the proxy target was hardcoded to
   `http://localhost:8000`, which cannot resolve inside a container. Now reads
   `VITE_API_PROXY_TARGET` and falls back to the old value, so the plain
   `npm run dev` workflow is unchanged.

2. **`backend/app/tests/test_submissions.py`** — the integration fixture hardcoded
   `postgresql://root@localhost:5432/hitl_svf_test`. Inside the container that host does
   not exist, so 24 tests errored at setup. Now reads `TEST_DATABASE_URL` with the same
   default; compose points it at a separate `hitl_svf_test` database so container test
   runs never touch development data.

### Build-portability bug found and fixed

`frontend/src/main.tsx:3` imports `../../bootstrap/assets/css/material-dashboard.css` —
the 28 MB Material Dashboard theme at the **repository root**, outside `frontend/`. The
host build works only because that relative path happens to resolve on disk; a build
context of `./frontend` cannot see it, and `npm run build` failed with
`UNRESOLVED_IMPORT`.

Fixed without moving project files: the frontend build context is the repository root
(`context: .`, `dockerfile: frontend/Dockerfile`) and the image mirrors the host layout as
`/repo/frontend` + `/repo/bootstrap`, so the relative import resolves identically. A
root `.dockerignore` keeps that larger context small. `bootstrap/` is mounted read-only in
dev — the app imports it, never writes it.

## Verification

Real runs, not assumptions:

- Base image tags confirmed to exist in the registry before use: `node:26-alpine`,
  `python:3.12-slim`, `postgres:17-alpine`, `nginx:alpine`.
- `docker compose config --quiet` → valid.
- `docker compose --profile prod build` → all three images build.
- `docker compose up -d` → `db` healthy, `backend` healthy, both frontends up.
- `curl localhost:8000/api/health` → ok (backend direct).
- `curl localhost:5173/api/health` → ok (through the Vite proxy, container networking).
- `curl localhost:8080/api/health` → ok (through nginx in the prod profile).
- `localhost:8080/supervisor` → 200, SPA deep-link fallback works.
- Prod HTML references the hashed built bundle, so it serves the real build.
- `docker compose exec backend pytest` → `69 passed, 1 skipped` (was 46 passed / 24 errors
  before the TEST_DATABASE_URL fix).
- Host `uv run pytest` → `69 passed, 1 skipped`; host `npm run build` → clean. The
  non-Docker workflow is unaffected.
- 16 migrations applied automatically in the container database via the app lifespan.

## Notes / Risks

- The default `POSTGRES_PASSWORD` is a local development value. Do not reuse it for any
  deployed environment.
- `frontend-prod` is a production-*style* target for local verification: no TLS, no
  auth hardening, and the MVP demo login is still not production identity management.
- Docling/PDF conversion is not installed in the image. PDF/DOCX uploads will record a
  conversion failure until the extra is added.
- The 28 MB `bootstrap/` theme is now part of the frontend build context. If it grows,
  consider moving the imported CSS into `frontend/` so the context can shrink again.
