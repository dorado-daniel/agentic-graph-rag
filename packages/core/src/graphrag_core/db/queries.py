from __future__ import annotations

from typing import Any

from graphrag_core.schemas import Claim, DocumentMeta, Entity, Relation, TextUnit


def upsert_document(doc: DocumentMeta) -> tuple[str, dict[str, Any]]:
    query = (
        "MERGE (d:Document {doc_id: $doc_id}) "
        "SET d.path = $path, d.title = $title, d.hash = $hash, "
        "d.created_at = $created_at "
        "RETURN d.doc_id AS doc_id"
    )
    params: dict[str, Any] = {
        "doc_id": doc.doc_id,
        "path": doc.path,
        "title": doc.title,
        "hash": doc.hash,
        "created_at": doc.created_at,
    }
    return query, params


def upsert_textunit(tu: TextUnit, doc_id: str) -> tuple[str, dict[str, Any]]:
    query = (
        "MERGE (t:TextUnit {tu_id: $tu_id}) "
        "SET t.doc_id = $doc_id, t.idx = $idx, t.text = $text, "
        "t.embedding = $embedding "
        "WITH t "
        "MERGE (d:Document {doc_id: $doc_id}) "
        "MERGE (d)-[:HAS_TEXTUNIT]->(t) "
        "RETURN t.tu_id AS tu_id"
    )
    params: dict[str, Any] = {
        "tu_id": tu.tu_id,
        "doc_id": doc_id,
        "idx": tu.idx,
        "text": tu.text,
        "embedding": tu.embedding,
    }
    return query, params


def upsert_entity(entity: Entity) -> tuple[str, dict[str, Any]]:
    query = (
        "MERGE (e:Entity {entity_id: $entity_id}) "
        "SET e.name = $name, e.type = $type, e.aliases = $aliases "
        "RETURN e.entity_id AS entity_id"
    )
    params: dict[str, Any] = {
        "entity_id": entity.entity_id,
        "name": entity.name,
        "type": entity.type,
        "aliases": entity.aliases,
    }
    return query, params


def upsert_claim(claim: Claim) -> tuple[str, dict[str, Any]]:
    query = (
        "MERGE (c:Claim {claim_id: $claim_id}) "
        "SET c.text = $text, c.confidence = $confidence "
        "RETURN c.claim_id AS claim_id"
    )
    params: dict[str, Any] = {
        "claim_id": claim.claim_id,
        "text": claim.text,
        "confidence": claim.confidence,
    }
    return query, params


def upsert_relation(relation: Relation) -> tuple[str, dict[str, Any]]:
    query = (
        "MATCH (s:Entity {entity_id: $source_id}) "
        "MATCH (t:Entity {entity_id: $target_id}) "
        "MERGE (s)-[r:RELATED {type: $rel_type}]->(t) "
        "SET r.confidence = $confidence, r.evidence_tu_ids = $evidence_tu_ids "
        "RETURN s.entity_id AS source, t.entity_id AS target"
    )
    params: dict[str, Any] = {
        "source_id": relation.source_entity_id,
        "target_id": relation.target_entity_id,
        "rel_type": relation.relation_type,
        "confidence": relation.confidence,
        "evidence_tu_ids": relation.evidence_tu_ids,
    }
    return query, params


def link_textunit_entity(tu_id: str, entity_id: str) -> tuple[str, dict[str, Any]]:
    query = (
        "MATCH (t:TextUnit {tu_id: $tu_id}) "
        "MATCH (e:Entity {entity_id: $entity_id}) "
        "MERGE (t)-[:MENTIONS]->(e) "
        "RETURN t.tu_id AS tu_id, e.entity_id AS entity_id"
    )
    params: dict[str, Any] = {"tu_id": tu_id, "entity_id": entity_id}
    return query, params


def link_claim_entity(claim_id: str, entity_id: str) -> tuple[str, dict[str, Any]]:
    query = (
        "MATCH (c:Claim {claim_id: $claim_id}) "
        "MATCH (e:Entity {entity_id: $entity_id}) "
        "MERGE (c)-[:ABOUT]->(e) "
        "RETURN c.claim_id AS claim_id, e.entity_id AS entity_id"
    )
    params: dict[str, Any] = {"claim_id": claim_id, "entity_id": entity_id}
    return query, params


def link_textunit_claim(tu_id: str, claim_id: str) -> tuple[str, dict[str, Any]]:
    query = (
        "MATCH (t:TextUnit {tu_id: $tu_id}) "
        "MATCH (c:Claim {claim_id: $claim_id}) "
        "MERGE (t)-[:SUPPORTS]->(c) "
        "RETURN t.tu_id AS tu_id, c.claim_id AS claim_id"
    )
    params: dict[str, Any] = {"tu_id": tu_id, "claim_id": claim_id}
    return query, params
