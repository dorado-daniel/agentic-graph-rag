---
title: Neo4j Basics
tags: [neo4j, graph-database, cypher]
date: "2025-05-15"
---

# Neo4j Basics

Neo4j is the world's leading graph database, developed by Neo4j, Inc.  It
stores data as nodes and relationships rather than tables and rows, making it
ideal for connected-data use cases.

## Data model

Neo4j uses a **property graph** model:

- **Nodes** represent entities (people, places, things).  Each node can have
  one or more **labels** (e.g. `:Person`, `:Company`) and **properties**
  (key-value pairs).
- **Relationships** connect two nodes with a direction and a type (e.g.
  `(:Person)-[:WORKS_AT]->(:Company)`).  Relationships can also have
  properties.

## Cypher query language

Cypher is Neo4j's declarative query language.  It uses ASCII-art patterns to
describe graph shapes:

```cypher
MATCH (p:Person)-[:WORKS_AT]->(c:Company {name: "Acme"})
RETURN p.name, c.name
```

Common operations:

- `MATCH` – find patterns in the graph.
- `CREATE` / `MERGE` – create or upsert nodes and relationships.
- `SET` – update properties.
- `DELETE` – remove nodes or relationships.
- `WITH` – chain query parts together.
- `RETURN` – specify what to return.

## Vector indexes

Since version 5.x, Neo4j supports **vector indexes** natively.  You can store
embeddings as node properties and query them with cosine similarity:

```cypher
CALL db.index.vector.queryNodes('my_index', 10, $embedding)
YIELD node, score
RETURN node.title, score
```

This makes Neo4j a combined **graph + vector** database, eliminating the need
for a separate vector store.

## Use cases

Neo4j is used in fraud detection, recommendation engines, identity and access
management, supply chain optimization, and knowledge graph applications.
Companies such as NASA, Walmart, eBay, and UBS use Neo4j in production.

## Community edition

The Neo4j Community Edition is free and open source under the GPL license.  It
supports a single database per server but includes full Cypher support, ACID
transactions, vector indexes, and the Bolt protocol for client connectivity.
