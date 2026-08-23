# VERILEARN Frontend

React 19, TypeScript, Vite, and Tailwind CSS frontend for the VERILEARN review workflow.

## Requirements

- Node.js 26 (project target)
- The backend running on `http://localhost:8000`

## Run locally

```bash
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to the backend. Override the target with
`VITE_API_PROXY_TARGET` when necessary.

## Quality checks

```bash
npm run build
npm run lint
```

The application shell reports `checking`, `connected`, or `offline` from
`GET /api/health`, so backend connectivity is visible rather than assumed.

## Docker

From the repository root:

```bash
docker compose up --build
```

The development container retains Vite hot reload and connects to the backend through the
Compose network.
