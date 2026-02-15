---
title: Running LLMs Locally with Ollama
tags: [ollama, llm, local-inference]
date: "2025-07-10"
---

# Running LLMs Locally with Ollama

Ollama is an open-source tool that makes it easy to run large language models
on your own hardware.  It supports macOS, Linux, and Windows (via WSL), and
provides a simple CLI and REST API.

## Installation

On Linux or macOS:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Ollama runs as a system service and exposes an HTTP API on port 11434.

## Pulling models

Ollama hosts a library of pre-quantized models.  To download a model:

```bash
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

Models are stored locally in `~/.ollama/models/`.

## Chat and embedding APIs

### Chat completion

```bash
curl http://localhost:11434/api/chat -d '{
  "model": "qwen3:8b",
  "messages": [{"role": "user", "content": "Hello!"}],
  "stream": false
}'
```

### Embeddings

```bash
curl http://localhost:11434/api/embed -d '{
  "model": "nomic-embed-text",
  "input": ["The quick brown fox jumps over the lazy dog"]
}'
```

The embeddings endpoint returns a list of float vectors, one per input string.

## OpenAI-compatible API

Ollama also exposes an OpenAI-compatible endpoint at `/v1/`.  This means you
can point any OpenAI SDK client at `http://localhost:11434/v1` and use Ollama
as a drop-in replacement for OpenAI, including structured output via JSON mode.

## Model selection

For this GraphRAG project we use:

- **nomic-embed-text** – a 768-dimension embedding model optimized for
  retrieval tasks.  It is lightweight (274 MB) and runs fast on CPU.
- **qwen3:8b** – a capable 8-billion-parameter chat model from Alibaba's Qwen
  team.  It supports structured JSON output and function calling.

## Resource considerations

Running LLMs locally requires adequate resources:

| Model            | VRAM (GPU) | RAM (CPU-only) | Disk   |
|------------------|-----------|----------------|--------|
| nomic-embed-text | 0.5 GB    | 1 GB           | 274 MB |
| qwen3:8b         | 6 GB      | 10 GB          | 4.9 GB |

GPU acceleration (NVIDIA CUDA or Apple Metal) is recommended for chat models
but not strictly required.  Embedding models run efficiently on CPU.

## Docker deployment

Ollama provides an official Docker image:

```yaml
services:
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
```

After starting the container, pull models with:

```bash
docker exec ollama ollama pull nomic-embed-text
docker exec ollama ollama pull qwen3:8b
```
