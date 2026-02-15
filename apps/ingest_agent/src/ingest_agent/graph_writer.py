"""Persist a fully resolved ingestion result to Neo4j."""

from __future__ import annotations

import logging

from graphrag_core.db.client import Neo4jClient
from graphrag_core.db.queries import (
    link_claim_entity,
    link_textunit_claim,
    link_textunit_entity,
    upsert_claim,
    upsert_document,
    upsert_entity,
    upsert_relation,
    upsert_textunit,
)
from graphrag_core.schemas import DocumentMeta, GraphDelta, TextUnit

logger = logging.getLogger(__name__)


async def write_document(client: Neo4jClient, doc: DocumentMeta) -> None:
    query, params = upsert_document(doc)
    await client.execute_write(query, params)
    logger.info("Upserted document %s", doc.doc_id)


async def write_textunit(client: Neo4jClient, tu: TextUnit) -> None:
    query, params = upsert_textunit(tu, tu.doc_id)
    await client.execute_write(query, params)


async def write_graph_delta(
    client: Neo4jClient,
    delta: GraphDelta,
    tu_id: str,
) -> None:
    """Write entities, relations, and claims from a single text-unit extraction."""

    # 1. Entities
    for entity in delta.entities:
        q, p = upsert_entity(entity)
        await client.execute_write(q, p)
        # Link textunit -> entity
        lq, lp = link_textunit_entity(tu_id, entity.entity_id)
        await client.execute_write(lq, lp)

    # 2. Relations
    for rel in delta.relations:
        q, p = upsert_relation(rel)
        await client.execute_write(q, p)

    # 3. Claims
    for claim in delta.claims:
        q, p = upsert_claim(claim)
        await client.execute_write(q, p)
        # Link textunit -> claim
        lq, lp = link_textunit_claim(tu_id, claim.claim_id)
        await client.execute_write(lq, lp)
        # Link claim -> entities
        for eid in claim.entity_ids:
            eq, ep = link_claim_entity(claim.claim_id, eid)
            await client.execute_write(eq, ep)


async def write_full_ingestion(
    client: Neo4jClient,
    doc: DocumentMeta,
    text_units: list[TextUnit],
    deltas: list[GraphDelta],
) -> None:
    """Orchestrate the full write: document, text-units, and graph deltas."""

    await write_document(client, doc)

    for tu in text_units:
        await write_textunit(client, tu)

    for tu, delta in zip(text_units, deltas, strict=True):
        await write_graph_delta(client, delta, tu.tu_id)

    logger.info(
        "Finished writing doc=%s  units=%d  entities=%d  relations=%d  claims=%d",
        doc.doc_id,
        len(text_units),
        sum(len(d.entities) for d in deltas),
        sum(len(d.relations) for d in deltas),
        sum(len(d.claims) for d in deltas),
    )
