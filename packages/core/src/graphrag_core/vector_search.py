from __future__ import annotations

import logging
from typing import Any

from graphrag_core.db.client import Neo4jClient
from graphrag_core.schemas import TextUnit

logger = logging.getLogger(__name__)

_QUERY_NODES_PROC = (
    "CALL db.index.vector.queryNodes($index_name, $k, $embedding) "
    "YIELD node, score "
    "{where_clause}"
    "RETURN node.tu_id AS tu_id, node.doc_id AS doc_id, node.idx AS idx, "
    "node.text AS text, node.embedding AS embedding, score "
    "ORDER BY score DESC"
)

_SEARCH_CLAUSE = (
    "MATCH (t:TextUnit) "
    "SEARCH t IN (VECTOR INDEX $index_name FOR $embedding LIMIT $k) "
    "SCORE AS score "
    "{where_clause}"
    "RETURN t.tu_id AS tu_id, t.doc_id AS doc_id, t.idx AS idx, "
    "t.text AS text, t.embedding AS embedding, score "
    "ORDER BY score DESC"
)


def _build_where(filters: dict[str, Any] | None, node_alias: str = "node") -> str:
    if not filters:
        return ""
    clauses: list[str] = []
    if "doc_ids" in filters:
        clauses.append(f"{node_alias}.doc_id IN $doc_ids")
    if clauses:
        return "WHERE " + " AND ".join(clauses) + " "
    return ""


async def vector_search_textunits(
    client: Neo4jClient,
    query_embedding: list[float],
    k: int = 10,
    filters: dict[str, Any] | None = None,
    index_name: str = "textunit_embedding",
    use_search_clause: bool = False,
) -> list[tuple[TextUnit, float]]:
    params: dict[str, Any] = {
        "index_name": index_name,
        "k": k,
        "embedding": query_embedding,
    }
    if filters and "doc_ids" in filters:
        params["doc_ids"] = filters["doc_ids"]

    if use_search_clause:
        where = _build_where(filters, node_alias="t")
        query = _SEARCH_CLAUSE.format(where_clause=where)
    else:
        where = _build_where(filters, node_alias="node")
        query = _QUERY_NODES_PROC.format(where_clause=where)

    records = await client.execute_read(query, params)

    results: list[tuple[TextUnit, float]] = []
    for rec in records:
        tu = TextUnit(
            tu_id=rec["tu_id"],
            doc_id=rec["doc_id"],
            idx=rec["idx"],
            text=rec["text"],
            embedding=rec.get("embedding") or [],
        )
        results.append((tu, float(rec["score"])))

    return results
