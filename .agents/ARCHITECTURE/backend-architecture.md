# Backend Architecture (agent brief)

FastAPI + Python 3.12 + PostgreSQL. Raw SQL through `psycopg`, parameterized only. **No ORM.**

## Entry points

- `backend/app/main.py` - app factory; `lifespan` runs `run_migrations()` on startup.
- `backend/app/api/routes/` - route modules, all mounted under `/api`. Docs at `/api/docs`.
- `backend/app/api/dependencies.py` - shared request dependencies.
- `backend/app/core/config.py` - settings; every optional integration is key-gated.

## Service layout (one module per layer concern)

| Layer | Modules |
| --- | --- |
| 1 Input | `services/submissions.py`, `services/parsing/markdown_converter.py` |
| 1.1 Access | `services/auth.py`, `services/admin.py` |
| 2.1/2.2 Claims | `services/claims/{analysis,ai_provider,grounding}.py` |
| 2.3 Parsing | `services/parsing/{documents,docx_parser,markdown_converter}.py` |
| 2.4 Crawler | `services/references/{crawler_sources,crawler_repository,pdf_downloader,crossref,verification}.py` |
| 3 + 4 Scoring/Routing | `services/scoring/routing.py` |
| 5 HITL | `services/review/queue.py`, `services/supervisors/evidence_workspace.py`, `services/second_brain/{graph,access,markdown_papers}.py` |
| 7 Feedback/Learning | `services/feedback/student.py`, `services/supervisors/dashboard.py`, `services/learning/policy.py` |

Keep parsing, verification, scoring, routing, and review as separate modules. Route handlers
stay thin: validate, delegate to a service, shape a schema from `app/schemas/`.

## Persistence rules

- Migrations are explicit SQL in `app/db/migrations/`, applied by `app/db/migrate.py`,
  tracked in `schema_migrations`. **Immutable once applied** - add a new file, never edit.
- Real table names differ from domain vocabulary: `document_references` (not `references`),
  `crossref_lookup_cache` (not `reference_lookup_cache`).
- Never overwrite a thesis version or a prior analysis record. Resubmission creates a version.
- Cache external lookups for both API economy and auditability.

## External sources

Crossref/DOI is the primary verifier; OpenAlex, arXiv, Unpaywall support it. Scopus, IEEE
Xplore, and Google Scholar (SerpAPI only) are optional and key-gated. A missing key disables
one source, never the run. Access-bypass sources (e.g. Sci-Hub) must never be integrated.

## AI boundaries

Claim analysis is deterministic and local by default. The optional provider path (OpenAI,
Anthropic, Ollama Cloud - configured in `ai_provider_settings`, keys encrypted with
`pgcrypto`) sends only extracted claims plus aligned citation metadata, never full thesis
text, and must cite supplied evidence IDs. Provider failure falls back to deterministic
output. Disagreement is stored as conflicting/unverified, never silently overwritten.

## Non-negotiables

- Uncertain, missing, low-confidence, or conflicting results are review-worthy.
- Audit every meaningful action: upload, parse, verify, route, decide.
- Never log full thesis text.
- Auto-approval only for low risk with confidence above `HIGH_CONFIDENCE_THRESHOLD` (0.82).

## Commands

```bash
uv sync
uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
uv run pytest
```
