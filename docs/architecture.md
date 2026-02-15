# Architecture

## High-level overview

```mermaid
flowchart LR
    subgraph ingestion [Ingestion Pipeline]
        MD[Markdown Files]
        IA[ingest-agent]
    end

    subgraph storage [Storage Layer]
        N4J[(Neo4j)]
    end

    subgraph inference [Inference]
        OLL[Ollama]
    end

    subgraph query [Query Pipeline]
        QA[query-agent]
        HTTP[HTTP API]
        MCP[MCP Server]
    end

    MD --> IA
    IA -->|embed| OLL
    IA -->|extract entities| OLL
    IA -->|MERGE nodes/rels| N4J
    QA -->|vector search| N4J
    QA -->|graph traversal| N4J
    QA -->|generate answer| OLL
    HTTP --> QA
    MCP --> QA
```

## Ingest agent pipeline

```mermaid
flowchart TD
    A[Receive markdown] --> B[Parse frontmatter]
    B --> C[Split into TextUnits]
    C --> D[Embed each TextUnit via Ollama]
    D --> E[Extract entities/relations/claims via LLM]
    E --> F[Validate GraphDelta]
    F --> G[MERGE Document node]
    G --> H[MERGE TextUnit nodes + embeddings]
    H --> I[MERGE Entity nodes]
    I --> J[MERGE Relation edges]
    J --> K[MERGE Claim nodes + edges]
```

## Query agent pipeline

```mermaid
flowchart TD
    Q[Question] --> E[Embed question]
    E --> VS[Vector search topK TextUnits]
    VS --> EX[Expand neighborhood 1-2 hops]
    EX --> CB[Build context bundle]
    CB --> LLM[Generate answer with citations]
    LLM --> R[Structured AnswerPayload]
```

## Deployment

```mermaid
flowchart LR
    subgraph k8s [Kubernetes Cluster]
        IA_POD[ingest-agent Pod]
        QA_POD[query-agent Pod]
        N4J_POD[Neo4j StatefulSet]
        OLL_POD[Ollama Deployment]
    end

    IA_POD --> N4J_POD
    IA_POD --> OLL_POD
    QA_POD --> N4J_POD
    QA_POD --> OLL_POD
```
