# Data Model

## Node labels and properties

### Document
| Property   | Type   | Constraint     |
|------------|--------|----------------|
| doc_id     | string | UNIQUE         |
| path       | string |                |
| title      | string |                |
| hash       | string |                |
| created_at | string |                |

### TextUnit
| Property   | Type         | Constraint     |
|------------|--------------|----------------|
| tu_id      | string       | UNIQUE         |
| doc_id     | string       |                |
| idx        | int          |                |
| text       | string       | FULLTEXT index |
| embedding  | list[float]  | VECTOR index   |

### Entity
| Property   | Type   | Constraint     |
|------------|--------|----------------|
| entity_id  | string | UNIQUE         |
| name       | string |                |
| type       | string |                |
| aliases    | list   |                |

### Claim
| Property   | Type   | Constraint     |
|------------|--------|----------------|
| claim_id   | string | UNIQUE         |
| text       | string |                |
| confidence | float  |                |

## Relationships

```
(Document)-[:HAS_TEXTUNIT]->(TextUnit)
(TextUnit)-[:MENTIONS]->(Entity)
(Entity)-[:RELATED {type, confidence, evidence_tu_ids}]->(Entity)
(TextUnit)-[:SUPPORTS]->(Claim)
(Claim)-[:ABOUT]->(Entity)
```

## Indexes

- **Uniqueness constraints**: Document.doc_id, TextUnit.tu_id, Entity.entity_id, Claim.claim_id
- **Vector index**: `textunit_embedding` on TextUnit.embedding (cosine, configurable dimensions)
- **Fulltext index**: `textunit_fulltext` on TextUnit.text
