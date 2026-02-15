FROM python:3.12-slim AS base

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock ./
COPY packages/core/pyproject.toml packages/core/pyproject.toml
COPY packages/core/src/ packages/core/src/
COPY apps/ingest_agent/pyproject.toml apps/ingest_agent/pyproject.toml
COPY apps/ingest_agent/src/ apps/ingest_agent/src/

RUN uv sync --frozen --package ingest-agent --no-dev

EXPOSE 8001

CMD ["uv", "run", "--package", "ingest-agent", "uvicorn", "ingest_agent.main:app", "--host", "0.0.0.0", "--port", "8001"]
