# VERILEARN frontend — React + Vite + Tailwind on Node.js 26 (matches .nvmrc).
#
# Targets:
#   dev  — Vite dev server with HMR, source bind-mounted by compose
#   prod — static build served by nginx, with /api proxied to the backend
#
# IMPORTANT: the build context is the REPOSITORY ROOT, not frontend/.
# src/main.tsx imports '../../bootstrap/assets/css/material-dashboard.css', which
# lives outside frontend/. The image therefore mirrors the repo layout
# (/repo/frontend + /repo/bootstrap) so that relative import resolves exactly as
# it does on the host.
#
# The app calls the backend with relative /api paths. In dev, Vite's proxy
# forwards them (target from VITE_API_PROXY_TARGET). In prod, nginx does.

FROM node:26-alpine AS deps

WORKDIR /repo/frontend

# Dependency layer: manifests only, so source edits do not invalidate it.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci


FROM deps AS dev

# Theme assets first: they change far less often than app source.
COPY bootstrap/ /repo/bootstrap/
COPY frontend/ ./

EXPOSE 5173
# --host binds 0.0.0.0 so the port is reachable from outside the container.
CMD ["npm", "run", "dev", "--", "--host"]


FROM deps AS build

COPY bootstrap/ /repo/bootstrap/
COPY frontend/ ./
RUN npm run build


FROM nginx:alpine AS prod

COPY --from=build /repo/frontend/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
