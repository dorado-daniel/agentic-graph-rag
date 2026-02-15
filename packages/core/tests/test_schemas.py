import pytest
from pydantic import ValidationError

from graphrag_core.schemas import (
    AnswerPayload,
    Citation,
    Claim,
    DocumentMeta,
    Entity,
    GraphDelta,
    GraphSignals,
    Relation,
    TextUnit,
)


class TestDocumentMeta:
    def test_create(self) -> None:
        doc = DocumentMeta(doc_id="d1", path="test.md")
        assert doc.doc_id == "d1"
        assert doc.title == ""

    def test_frozen(self) -> None:
        doc = DocumentMeta(doc_id="d1", path="test.md")
        with pytest.raises(ValidationError):
            doc.doc_id = "d2"  # type: ignore[misc]


class TestTextUnit:
    def test_create(self) -> None:
        tu = TextUnit(tu_id="t1", doc_id="d1", idx=0, text="hello")
        assert tu.tu_id == "t1"
        assert tu.embedding == []

    def test_frozen(self) -> None:
        tu = TextUnit(tu_id="t1", doc_id="d1", idx=0, text="hello")
        with pytest.raises(ValidationError):
            tu.text = "other"  # type: ignore[misc]


class TestEntity:
    def test_create(self) -> None:
        ent = Entity(entity_id="e1", name="Test")
        assert ent.type == "UNKNOWN"
        assert ent.aliases == []

    def test_with_aliases(self) -> None:
        ent = Entity(entity_id="e1", name="Test", aliases=["t", "tst"])
        assert len(ent.aliases) == 2


class TestRelation:
    def test_create(self) -> None:
        rel = Relation(
            source_entity_id="e1",
            target_entity_id="e2",
            relation_type="USES",
        )
        assert rel.confidence == 1.0
        assert rel.evidence_tu_ids == []


class TestClaim:
    def test_create(self) -> None:
        claim = Claim(claim_id="c1", text="Some claim")
        assert claim.confidence == 1.0
        assert claim.entity_ids == []


class TestGraphDelta:
    def test_empty(self) -> None:
        gd = GraphDelta()
        assert gd.entities == []
        assert gd.relations == []
        assert gd.claims == []

    def test_populated(self) -> None:
        gd = GraphDelta(
            entities=[Entity(entity_id="e1", name="A")],
            relations=[
                Relation(
                    source_entity_id="e1",
                    target_entity_id="e2",
                    relation_type="R",
                )
            ],
            claims=[Claim(claim_id="c1", text="C")],
        )
        assert len(gd.entities) == 1
        assert len(gd.relations) == 1
        assert len(gd.claims) == 1


class TestAnswerPayload:
    def test_create(self) -> None:
        ap = AnswerPayload(answer="The answer is 42.")
        assert ap.confidence == 0.0
        assert ap.citations == []

    def test_with_citations(self) -> None:
        ap = AnswerPayload(
            answer="Response",
            citations=[Citation(doc_id="d1", tu_id="t1", excerpt="text")],
            graph_signals=GraphSignals(entities=["e1"], relations=["r1"]),
            confidence=0.8,
        )
        assert len(ap.citations) == 1
        assert ap.confidence == 0.8

    def test_confidence_bounds(self) -> None:
        with pytest.raises(ValidationError):
            AnswerPayload(answer="X", confidence=1.5)
        with pytest.raises(ValidationError):
            AnswerPayload(answer="X", confidence=-0.1)
