---
title: What is GraphRAG?
tags: [graphrag, rag, knowledge-graph]
date: "2025-06-01"
---

# What is GraphRAG?

GraphRAG is an advanced approach to Retrieval-Augmented Generation that combines
traditional vector-based retrieval with knowledge graph traversal.  It was
introduced by Microsoft Research as a way to improve the faithfulness and
completeness of LLM-generated answers over large document collections.

## How it works

The GraphRAG pipeline has two main phases:

### Ingestion

1. Documents are split into **text units** (chunks).
2. Each text unit is embedded using an embedding model (e.g. `nomic-embed-text`).
3. An LLM extracts **entities**, **relations**, and **claims** from each chunk.
4. The extracted knowledge is stored as nodes and edges in a graph database.

### Retrieval

1. A user question is embedded into the same vector space.
2. The system performs a **vector search** to find the most relevant text units.
3. It then **expands the neighbourhood** in the knowledge graph by following
   entity relationships 1-2 hops outward.
4. The combined context (text + graph signals) is fed to the LLM to generate a
   grounded, cited answer.

## Advantages over plain RAG

| Feature              | Plain RAG        | GraphRAG               |
|----------------------|------------------|------------------------|
| Retrieval method     | Vector only      | Vector + graph hops    |
| Entity awareness     | None             | Explicit entity nodes  |
| Multi-hop reasoning  | Limited          | Native graph traversal |
| Citation granularity | Chunk-level      | Chunk + entity + claim |

## Key components

- **Neo4j** – graph and vector database that stores the knowledge graph.
- **Ollama** – local LLM inference server for both embedding and chat.
- **PydanticAI** – agent framework for structured LLM output.
- **FastAPI** – HTTP API layer for the ingest and query services.

## Community and ecosystem

GraphRAG builds on ideas from knowledge graph construction, information
extraction, and retrieval-augmented generation.  Related projects include
LlamaIndex's Knowledge Graph index, LangChain graph chains, and the original
Microsoft GraphRAG paper.

GraphRAG is particularly useful for enterprise knowledge management, legal
document analysis, scientific literature review, and any domain where entities
and their relationships carry important semantic information.
