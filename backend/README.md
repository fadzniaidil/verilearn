# HITL-SVF Backend

FastAPI backend for HITL-SVF.

## Run Locally

```bash
uv sync
uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
```

Default local database:

```text
postgresql://root@localhost:5432/hitl_svf
```

Override it with `DATABASE_URL` when needed.

Health endpoint:

```text
GET /api/health
```

## Markdown Conversion

Uploaded thesis versions are converted into Markdown review copies. Supported document formats such as PDF and DOCX use Docling for conversion.

PDF conversion is configured to run Docling on CPU. This avoids local failures when CUDA is installed or detected but is not compatible with the available GPU.

## Test

```bash
uv run pytest
```
