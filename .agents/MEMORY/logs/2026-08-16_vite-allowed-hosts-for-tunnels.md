# 2026-08-16 — Allow tunnel hosts through the Vite dev server

## Changed files

- `frontend/vite.config.ts`
- `docker-compose.yml`

## What changed

Vite 8's dev server rejects any `Host` header it does not recognise, so serving
the frontend through an ngrok tunnel returned
`Blocked request. This host ("<subdomain>.ngrok-free.dev") is not allowed.`

`vite.config.ts` now sets `server.allowedHosts` to `.ngrok-free.dev` and
`.ngrok-free.app` (a leading dot matches every subdomain of that provider), plus
anything listed in the comma-separated `VITE_ALLOWED_HOSTS` env var. The compose
`frontend` service passes `VITE_ALLOWED_HOSTS` through so other tunnels or
hostnames can be allowed without editing the config.

Only the Host allowlist changed — the `/api` proxy is untouched, and because the
proxy keeps API calls same-origin, backend `CORS_ORIGINS` needs no change for
tunnelled access.

## Verification

- `docker compose up -d frontend`, then:
  - `curl localhost:5173/` → 200
  - `curl -H 'Host: runaround-siesta-vanquish.ngrok-free.dev' localhost:5173/` → 200
    (previously the blocked-request error page)

## Notes / risks

- Dev-server only; `npm run build` output is unaffected.
- Allowing a wildcard subdomain is appropriate for local demos but means any
  ngrok subdomain pointed at this port is served. Do not use the dev server as a
  public deployment.
- HMR over a tunnel may still need an explicit `server.hmr.clientPort`; the page
  loads fine without it, only live reload is affected.
