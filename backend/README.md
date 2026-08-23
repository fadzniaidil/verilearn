# VERILEARN Backend

FastAPI backend for VERILEARN.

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
postgresql://root@localhost:5432/verilearn
```

The migration runner creates the `verilearn` database when the configured
PostgreSQL role can connect to the maintenance database:

```bash
DATABASE_URL=postgresql://root@localhost:5432/verilearn uv run python -m app.db.migrate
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

Reference verification endpoint:

```text
POST /api/submissions/{id}/verify-references
```

The verifier returns `ReferenceVerificationBatch` records with Crossref
metadata, confidence, status, uncertainty flags, and `evidence_json` containing
lookup details and DOI/title/author/year match features. Missing, failed,
uncertain, or conflicting matches remain review-worthy.

## Markdown Conversion

Uploaded thesis versions are converted into Markdown review copies. Supported document formats such as PDF and DOCX use Docling for conversion.

PDF conversion is configured to run Docling on CPU. This avoids local failures when CUDA is installed or detected but is not compatible with the available GPU.

## Test

```bash
uv run pytest
```
