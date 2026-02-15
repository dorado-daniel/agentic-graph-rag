# GraphRAG Agentic

Local-first Graph RAG system with agentic ingestion and retrieval, powered by Ollama, Neo4j, PydanticAI, and MCP.

## Stack

- **LLM / Embeddings**: Ollama (configurable models; defaults: `nomic-embed-text` for embeddings, `qwen3:8b` for chat)
- **Graph + Vector DB**: Neo4j Community 5.x (Cypher + vector indexes)
- **Agent framework**: PydanticAI (structured output, no LangChain)
- **API**: FastAPI (HTTP) + MCP server (tool-usage)
- **Infra**: Docker Compose (local dev) / Helm charts (Kubernetes)

## Monorepo layout

```
packages/core/          graphrag-core: shared config, schemas, DB client, chunker, Ollama client
apps/ingest_agent/      Ingest agent: markdown processing, entity extraction, graph writing
apps/query_agent/       Query agent: vector+graph retrieval, answer generation, MCP server
deploy/                 docker-compose.yml + Helm charts
scripts/                Initialization and utility scripts
docs/                   Architecture, data model, run guides
```

## Quick start

```bash
uv sync --all-packages

cd deploy && docker compose up -d

uv run python -m graphrag_core.db.init

bash scripts/load_sample_docs.sh
```

See [docs/run-local.md](docs/run-local.md) for detailed local setup and [docs/run-k8s.md](docs/run-k8s.md) for Kubernetes deployment.
