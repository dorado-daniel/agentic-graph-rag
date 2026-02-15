from __future__ import annotations

import asyncio
import logging

from graphrag_core.config import get_settings
from graphrag_core.db.client import Neo4jClient

logger = logging.getLogger(__name__)

CONSTRAINTS = [
    "CREATE CONSTRAINT doc_id_unique IF NOT EXISTS FOR (d:Document) REQUIRE d.doc_id IS UNIQUE",
    "CREATE CONSTRAINT tu_id_unique IF NOT EXISTS FOR (t:TextUnit) REQUIRE t.tu_id IS UNIQUE",
    "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE",
    "CREATE CONSTRAINT claim_id_unique IF NOT EXISTS FOR (c:Claim) REQUIRE c.claim_id IS UNIQUE",
]

FULLTEXT_INDEX = (
    "CREATE FULLTEXT INDEX textunit_fulltext IF NOT EXISTS FOR (t:TextUnit) ON EACH [t.text]"
)


def _vector_index_query(dimensions: int) -> str:
    return (
        "CREATE VECTOR INDEX textunit_embedding IF NOT EXISTS "
        "FOR (t:TextUnit) ON (t.embedding) "
        "OPTIONS {indexConfig: {"
        f"`vector.dimensions`: {dimensions}, "
        "`vector.similarity_function`: 'cosine'"
        "}}"
    )


async def init_db() -> None:
    settings = get_settings()
    async with Neo4jClient(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password.get_secret_value(),
        database=settings.neo4j_database,
    ) as client:
        for stmt in CONSTRAINTS:
            logger.info("Executing: %s", stmt[:60])
            await client.execute_write_no_tx(stmt)

        vec_stmt = _vector_index_query(settings.embedding_dimensions)
        logger.info("Executing: %s", vec_stmt[:60])
        await client.execute_write_no_tx(vec_stmt)

        logger.info("Executing: %s", FULLTEXT_INDEX[:60])
        await client.execute_write_no_tx(FULLTEXT_INDEX)

        logger.info("Neo4j schema initialization complete")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(init_db())
