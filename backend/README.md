# VERILEARN Backend

FastAPI backend for VERILEARN.

## Run Locally

```bash
uv sync
uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
```

Searchable PDFs use their embedded text layer through `pypdfium2`; PDFs with
less than 85% readable pages use Docling for layout extraction and OCR. DOCX
uses `python-docx`. Install the optional PDF conversion tools only on platforms
with compatible Docling/Torch wheels:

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
Docling/Torch wheels are available. DOCX, text, and Markdown uploads still work
without that extra; PDF conversion will be recorded as failed and can be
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

Uploaded thesis versions are converted into Markdown review copies. The PDF text
path is marked for human review because scanned pages, figures, and layout can
be absent from that copy. Docling handles PDFs that need OCR. Its CPU worker has
configurable defaults of 100 pages (`PDF_OCR_MAX_PAGES`) and 600 seconds
(`PDF_OCR_TIMEOUT_SECONDS`). Larger or timed-out files retain the uploaded version,
record a conversion failure, and require supervisor inspection.
If a scanned originality report precedes a sufficiently searchable thesis section,
the report can be omitted from the review copy with an explicit omitted-page warning.

PDF conversion is configured to run Docling on CPU. This avoids local failures when CUDA is installed or detected but is not compatible with the available GPU.

## Test

```bash
uv run pytest
```
