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
from graphrag_core.schemas import Claim, DocumentMeta, Entity, Relation, TextUnit


class TestUpsertDocument:
    def test_query_uses_merge(self, sample_doc: DocumentMeta) -> None:
        query, params = upsert_document(sample_doc)
        assert "MERGE" in query
        assert params["doc_id"] == "doc-001"

    def test_params_complete(self, sample_doc: DocumentMeta) -> None:
        _, params = upsert_document(sample_doc)
        assert "path" in params
        assert "title" in params
        assert "hash" in params
        assert "created_at" in params


class TestUpsertTextUnit:
    def test_query_structure(self, sample_textunit: TextUnit) -> None:
        query, params = upsert_textunit(sample_textunit, "doc-001")
        assert "MERGE" in query
        assert "HAS_TEXTUNIT" in query
        assert params["tu_id"] == "tu-001"
        assert params["doc_id"] == "doc-001"

    def test_embedding_in_params(self, sample_textunit: TextUnit) -> None:
        _, params = upsert_textunit(sample_textunit, "doc-001")
        assert "embedding" in params
        assert len(params["embedding"]) == 768


class TestUpsertEntity:
    def test_query_structure(self, sample_entity: Entity) -> None:
        query, params = upsert_entity(sample_entity)
        assert "MERGE" in query
        assert params["entity_id"] == "ent-001"
        assert params["name"] == "GraphRAG"
        assert params["aliases"] == ["Graph RAG", "graph-rag"]


class TestUpsertClaim:
    def test_query_structure(self, sample_claim: Claim) -> None:
        query, params = upsert_claim(sample_claim)
        assert "MERGE" in query
        assert params["claim_id"] == "claim-001"
        assert params["confidence"] == 0.85


class TestUpsertRelation:
    def test_query_structure(self, sample_relation: Relation) -> None:
        query, params = upsert_relation(sample_relation)
        assert "MATCH" in query
        assert "MERGE" in query
        assert "RELATED" in query
        assert params["source_id"] == "ent-001"
        assert params["target_id"] == "ent-002"
        assert params["rel_type"] == "USES"


class TestLinkTextunitEntity:
    def test_query_structure(self) -> None:
        query, params = link_textunit_entity("tu-001", "ent-001")
        assert "MENTIONS" in query
        assert params["tu_id"] == "tu-001"
        assert params["entity_id"] == "ent-001"


class TestLinkClaimEntity:
    def test_query_structure(self) -> None:
        query, params = link_claim_entity("claim-001", "ent-001")
        assert "ABOUT" in query
        assert params["claim_id"] == "claim-001"
        assert params["entity_id"] == "ent-001"


class TestLinkTextunitClaim:
    def test_query_structure(self) -> None:
        query, params = link_textunit_claim("tu-001", "claim-001")
        assert "SUPPORTS" in query
        assert params["tu_id"] == "tu-001"
        assert params["claim_id"] == "claim-001"
