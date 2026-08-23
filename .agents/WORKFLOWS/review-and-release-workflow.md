# Review and Release Workflow

## Before calling a change done

- [ ] Backend: `uv run pytest` passes.
- [ ] Frontend: `npm run build` and `npm run lint` pass.
- [ ] Migrations apply cleanly on a fresh database.
- [ ] No request/response shape changed silently.
- [ ] No thesis text is logged or sent to an external service.
- [ ] Uncertain / conflicting outcomes still route to a human.
- [ ] `ARCHITECTURE.md` reflects any new route, table, service module, or page.
- [ ] A dated `.agents/MEMORY/logs/` entry exists with changed files, what changed, verification performed,
      and remaining risks.

## Running the stack

First run only: copy `.env.example` to `.env` and set `POSTGRES_PASSWORD`. It has
no default on purpose, so no database credential is committed to this repository,
and `docker compose up` fails without it.

```bash
docker compose up --build
```

```bash
docker compose exec backend pytest
```

Dev: backend `:8000`, frontend `:5173`, Postgres `:5432`. The `prod` profile serves the built
SPA behind nginx on `:8080`. Docling is not installed in the image, so PDF conversion records
a failure until the `document-conversion` extra is added.

## Reporting

State test results honestly, including failures and anything skipped. If part of the scope
was left out, say which part and why.
