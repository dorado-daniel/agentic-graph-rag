from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class DocumentMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    doc_id: str
    path: str
    title: str = ""
    hash: str = ""
    created_at: str = ""
    metadata: dict[str, str] = Field(default_factory=dict)


class TextUnit(BaseModel):
    model_config = ConfigDict(frozen=True)

    tu_id: str
    doc_id: str
    idx: int
    text: str
    start_offset: int = 0
    end_offset: int = 0
    embedding: list[float] = Field(default_factory=list)


class Entity(BaseModel):
    model_config = ConfigDict(frozen=True)

    entity_id: str
    name: str
    type: str = "UNKNOWN"
    aliases: list[str] = Field(default_factory=list)


class Relation(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_entity_id: str
    target_entity_id: str
    relation_type: str
    confidence: float = 1.0
    evidence_tu_ids: list[str] = Field(default_factory=list)


class Claim(BaseModel):
    model_config = ConfigDict(frozen=True)

    claim_id: str
    text: str
    confidence: float = 1.0
    entity_ids: list[str] = Field(default_factory=list)


class GraphDelta(BaseModel):
    entities: list[Entity] = Field(default_factory=list)
    relations: list[Relation] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)


class Citation(BaseModel):
    model_config = ConfigDict(frozen=True)

    doc_id: str
    tu_id: str
    excerpt: str = ""


class GraphSignals(BaseModel):
    entities: list[str] = Field(default_factory=list)
    relations: list[str] = Field(default_factory=list)


class AnswerPayload(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    graph_signals: GraphSignals = Field(default_factory=GraphSignals)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
