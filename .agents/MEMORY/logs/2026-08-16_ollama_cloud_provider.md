# Ollama Cloud provider

## Changed files

- Added migration `025_add_ollama_ai_provider.sql` to permit the `ollama` provider.
- Extended backend configuration, admin settings, connection testing, and claim assessment
  to use Ollama Cloud's authenticated native API.
- Added Ollama Cloud to the admin provider selector and environment examples.
- Updated architecture, project plan, and stable project memory.

## Behavior

- Admins can select Ollama Cloud, enter a model and API key, save it encrypted, and run a
  bounded connection test.
- Testing from the admin form first persists the currently visible provider, model, and key,
  preventing a test from accidentally using the previously saved provider.
- Authentication and authorization failures report actionable 401/403 messages.
- Claim assessment sends only grounded claims and retrieved ingested-paper excerpts, requests
  JSON-schema output, validates cited evidence IDs through the existing analysis pipeline,
  and retains mandatory human-review routing for uncertain or conflicting results.
- The exact schema is also included in the Ollama prompt to improve structured-output
  reliability; prose or malformed responses are rejected and never stored as assessments.

## Verification

- `docker compose exec -T backend pytest -q app/tests/test_claim_ai_provider.py` — 4 passed.
- `npm run build` in `frontend/` — passed (existing large-chunk advisory only).
- `git diff --check` — passed.

## Remaining notes

- A live connection test requires an Ollama Cloud API key with access to the selected model.
