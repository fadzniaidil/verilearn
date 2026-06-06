# HITL-SVF Backend

FastAPI backend for HITL-SVF.

## Run Locally

```bash
uv sync
uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
```

PDF/DOCX Markdown conversion uses Docling and is optional for local API
startup. Install it only on platforms with compatible Docling/Torch wheels:

```bash
uv sync --extra document-conversion
```

Default local PostgreSQL database:

```text
postgresql://root@localhost:5432/hitl_svf
```

The migration runner creates the `hitl_svf` database when the configured
PostgreSQL role can connect to the maintenance database:

```bash
DATABASE_URL=postgresql://root@localhost:5432/hitl_svf uv run python -m app.db.migrate
```

Override `DATABASE_URL` when using a different local role, password, port, or
database name.

On Intel macOS, do not install the `document-conversion` extra unless compatible
Docling/Torch wheels are available. Text and Markdown uploads still work without
that extra; PDF/DOCX Markdown conversion will be recorded as failed and can be
regenerated later after installing the optional dependency.

Health endpoint:

```text
GET /api/health
```

AI Reference Crawler endpoint:

```text
POST /api/submissions/{id}/crawl-references
```

The crawler returns `ReferenceVerificationBatch` records with Crossref metadata,
confidence, status, uncertainty flags, and `evidence_json` for searched sources,
indexed sources, match features, and planned sources not checked. The older
`POST /api/submissions/{id}/verify-references` route remains available as a
compatibility alias.

Cron-friendly crawler job endpoints:

```text
POST /api/crawler/jobs
GET /api/crawler/items
GET /api/crawler/jobs/{job_id}
GET /api/crawler/artifacts/{artifact_id}/markdown
```

`POST /api/crawler/jobs` accepts raw reference inputs and can run metadata
crawling, source search, similarity matching, existence validation, and optional
open-PDF download. Downloaded PDFs are converted to Markdown when the optional
document-conversion dependency is installed. Jobs and items remain
`review_required` / `pending_human_review` by default so supervisors can verify
the crawler evidence.

Use `GET /api/crawler/items` to list crawled papers directly. Supported query
filters are `job_id`, `review_status`, `status`, and `limit`.

Crossref / DOI lookup is implemented. Scopus, IEEE Xplore, ACM Digital Library,
and Google Scholar are recorded as `not_configured` until compliant API
credentials, rate limits, and source terms are configured. The crawler does not
bypass paywalls or scrape sources without an approved API path.

## Markdown Conversion

Uploaded thesis versions are converted into Markdown review copies. Supported document formats such as PDF and DOCX use Docling for conversion.

PDF conversion is configured to run Docling on CPU. This avoids local failures when CUDA is installed or detected but is not compatible with the available GPU.

## Test

```bash
uv run pytest
```
