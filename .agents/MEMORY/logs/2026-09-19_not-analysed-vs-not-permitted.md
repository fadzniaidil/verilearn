# 2026-09-19 — "Not analysed yet" is not "you may not see this"

Reported as two 404s from the supervisor screen:

```
GET /api/submissions/{id}/knowledge-graph                      404
GET /api/supervisors/{id}/submissions/{id}/evidence-workspace  404
```

Suite: **253 passed** (was 250). Frontend build and lint clean.

## Cause

Not a bug in the data. Both routes scope to the submission's **current** version,
and version 4 of that submission was uploaded and never analysed:

```
v1 failed | v2 parsed | v3 parsed | v4 (never parsed)  <- current
```

## The actual defect

Both routes check authorization, then answer `404` on a miss. But `404` is this
API's *deliberate* unauthorized response — chosen so a probe cannot confirm that
a record exists. Using it for "nothing to show yet" as well left a supervisor
unable to tell a permissions problem from a draft awaiting analysis, and only one
of those is something they can act on.

## The change

Once access is established, an unanalysed current version returns **409** with an
actionable sentence: *"The current thesis version has not been analysed yet…
Run analysis on the current version first."* This matches how scoring already
reports the same state (`CurrentVersionNotAnalyzedError` → 409).

The evidence-workspace service raises the same `KeyError` for "not assigned to
you" and for "assigned but unparsed", so the route re-checks assignment with
`can_view_submission` before choosing. Confirming the first case would tell a
caller that a submission they cannot see exists, so that path stays a flat 404.
Tests pin both directions, including that an unrelated student still gets 404.

## Frontend: the message was reaching the user as raw JSON

Every API module did `throw new Error(await response.text())`, so FastAPI's
`{"detail": "..."}` reached the UI braces and all. Added `src/api/errors.ts`
(`readApiError`) and applied it across **all 13 modules**, not only the two in
the report — the same "fix the pattern, not the named instance" lesson as the
verification-source sweep. It also joins Pydantic validation-error lists, and
falls back to the raw body then the status code so nothing is swallowed.

Three `response.text()` calls remain and are correct: they read markdown bodies,
not errors.

## Verification

- `uv run pytest` → 253 passed (3 new). `npm run build`, `npm run lint` clean.
- Live: both routes now return 409 with the message; anonymous still gets 401.
- In the browser, clicking "Relationship graph" shows the sentence itself rather
  than a 404.

## Note

A script bug during this work: the guard that decided whether to add the
`readApiError` import tested the string *after* substitution, so it was always
already present and two files silently lost their import. Caught by `tsc`. Worth
remembering that a post-substitution check cannot answer a pre-substitution
question.
