# Run locally with Docker Compose

## Prerequisites

- Docker and Docker Compose v2
- uv (https://docs.astral.sh/uv/)
- curl (for loading sample docs)

## Steps

### 1. Install dependencies

```bash
uv sync --all-packages
```

### 2. Start infrastructure

```bash
cd deploy
docker compose up -d
```

Wait for Neo4j and Ollama to become healthy:

```bash
docker compose ps
```

### 3. Pull Ollama models

```bash
docker compose exec ollama ollama pull nomic-embed-text
docker compose exec ollama ollama pull qwen3:8b
```

### 4. Initialize Neo4j schema

```bash
uv run python -m graphrag_core.db.init
```

### 5. Ingest sample documents

```bash
bash scripts/load_sample_docs.sh
```

### 6. Query

```bash
curl -s -X POST http://localhost:8002/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What topics are covered in the documents?"}' \
  | python3 -m json.tool
```

### 7. Stop

```bash
cd deploy
docker compose down
```

Add `-v` to also remove persistent volumes.
