"""Retrieval layer: vector search + graph neighbourhood expansion."""

from __future__ import annotations

import logging
from typing import Any

from graphrag_core.db.client import Neo4jClient
from graphrag_core.schemas import TextUnit
from graphrag_core.vector_search import vector_search_textunits

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------
# Graph expansion queries
# ------------------------------------------------------------------

_ENTITIES_FOR_TEXTUNITS = (
    "MATCH (t:TextUnit)-[:MENTIONS]->(e:Entity) "
    "WHERE t.tu_id IN $tu_ids "
    "RETURN DISTINCT e.entity_id AS entity_id, e.name AS name, e.type AS type"
)

_EXPAND_NEIGHBOURHOOD = (
    "MATCH (e:Entity {entity_id: $entity_id})"
    "-[r:RELATED*1..{hops}]-(neighbour:Entity) "
    "RETURN DISTINCT neighbour.entity_id AS entity_id, "
    "neighbour.name AS name, neighbour.type AS type, "
    "type(r[0]) AS rel_type"
)

_CLAIMS_FOR_ENTITIES = (
    "MATCH (c:Claim)-[:ABOUT]->(e:Entity) "
    "WHERE e.entity_id IN $entity_ids "
    "RETURN DISTINCT c.claim_id AS claim_id, c.text AS text, c.confidence AS confidence"
)


# ------------------------------------------------------------------
# Data classes for retrieval context
# ------------------------------------------------------------------


class RetrievedEntity:
    __slots__ = ("entity_id", "name", "type")

    def __init__(self, entity_id: str, name: str, type: str = "UNKNOWN") -> None:
        self.entity_id = entity_id
        self.name = name
        self.type = type


class RetrievedClaim:
    __slots__ = ("claim_id", "text", "confidence")

    def __init__(self, claim_id: str, text: str, confidence: float = 1.0) -> None:
        self.claim_id = claim_id
        self.text = text
        self.confidence = confidence


class RetrievalContext:
    """Everything the generator needs to synthesise an answer."""

    def __init__(
        self,
        text_units: list[tuple[TextUnit, float]],
        entities: list[RetrievedEntity],
        claims: list[RetrievedClaim],
    ) -> None:
        self.text_units = text_units
        self.entities = entities
        self.claims = claims

    def as_prompt_context(self) -> str:
        """Flatten into a string suitable for injecting into the generator prompt."""
        parts: list[str] = []

        parts.append("## Relevant text chunks (ranked by similarity)")
        for i, (tu, score) in enumerate(self.text_units, 1):
            parts.append(f"\n### Chunk {i}  (score={score:.3f}, doc={tu.doc_id}, tu={tu.tu_id})")
            parts.append(tu.text)

        if self.entities:
            parts.append("\n## Entities found in the graph")
            for e in self.entities:
                parts.append(f"- {e.name} ({e.type})")

        if self.claims:
            parts.append("\n## Related claims")
            for c in self.claims:
                parts.append(f"- {c.text}  [confidence={c.confidence:.2f}]")

        return "\n".join(parts)


# ------------------------------------------------------------------
# Retriever
# ------------------------------------------------------------------


async def retrieve(
    client: Neo4jClient,
    query_embedding: list[float],
    *,
    k: int = 10,
    hops: int = 2,
    filters: dict[str, Any] | None = None,
) -> RetrievalContext:
    """Perform vector search, expand the graph neighbourhood, and fetch claims."""

    # 1. Vector search
    tu_results = await vector_search_textunits(client, query_embedding, k=k, filters=filters)

    if not tu_results:
        return RetrievalContext(text_units=[], entities=[], claims=[])

    tu_ids = [tu.tu_id for tu, _ in tu_results]

    # 2. Find entities mentioned by top text units
    entity_records = await client.execute_read(_ENTITIES_FOR_TEXTUNITS, {"tu_ids": tu_ids})
    direct_entities = {
        r["entity_id"]: RetrievedEntity(r["entity_id"], r["name"], r.get("type", "UNKNOWN"))
        for r in entity_records
    }

    # 3. Expand neighbourhood
    all_entities: dict[str, RetrievedEntity] = dict(direct_entities)
    for eid in list(direct_entities.keys()):
        query = _EXPAND_NEIGHBOURHOOD.replace("{hops}", str(hops))
        neighbours = await client.execute_read(query, {"entity_id": eid})
        for n in neighbours:
            if n["entity_id"] not in all_entities:
                all_entities[n["entity_id"]] = RetrievedEntity(
                    n["entity_id"], n["name"], n.get("type", "UNKNOWN")
                )

    # 4. Fetch claims linked to entities
    entity_ids = list(all_entities.keys())
    claims: list[RetrievedClaim] = []
    if entity_ids:
        claim_records = await client.execute_read(_CLAIMS_FOR_ENTITIES, {"entity_ids": entity_ids})
        claims = [
            RetrievedClaim(r["claim_id"], r["text"], float(r.get("confidence", 1.0)))
            for r in claim_records
        ]

    return RetrievalContext(
        text_units=tu_results,
        entities=list(all_entities.values()),
        claims=claims,
    )
