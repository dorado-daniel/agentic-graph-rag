FROM python:3.12-slim AS base

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock ./
COPY packages/core/pyproject.toml packages/core/pyproject.toml
COPY packages/core/src/ packages/core/src/
COPY apps/query_agent/pyproject.toml apps/query_agent/pyproject.toml
COPY apps/query_agent/src/ apps/query_agent/src/

RUN uv sync --frozen --package query-agent --no-dev

EXPOSE 8002

CMD ["uv", "run", "--package", "query-agent", "uvicorn", "query_agent.main:app", "--host", "0.0.0.0", "--port", "8002"]
