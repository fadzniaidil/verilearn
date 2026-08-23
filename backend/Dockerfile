# VERILEARN backend — FastAPI on Python 3.12 (matches .python-version).
#
# Targets:
#   dev  — dev dependencies + uvicorn --reload, source bind-mounted by compose
#   prod — runtime dependencies only, no reload, non-root
#
# Docling remains optional for PDF conversion. DOCX conversion uses python-docx,
# which is part of the normal runtime dependency set.

FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH"

# curl is used by the compose healthcheck.
RUN apt-get update \
    && apt-get install --no-install-recommends -y curl libgl1 libglib2.0-0 libxcb1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv

WORKDIR /app

# Dependency layer: copy only the manifests so edits to app code do not
# invalidate the cached dependency install.
COPY pyproject.toml uv.lock ./


FROM base AS dev

RUN uv sync --frozen --extra document-conversion --no-install-project

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]


FROM base AS prod

RUN uv sync --frozen --extra document-conversion --no-dev --no-install-project

COPY . .

# Storage holds uploaded thesis files and crawler downloads. Compose mounts a
# volume here; chown so the non-root user can write to it either way.
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/storage \
    && chown -R app:app /app

USER app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
