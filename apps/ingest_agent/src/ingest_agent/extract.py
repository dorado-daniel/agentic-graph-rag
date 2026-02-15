"""Entity / relation / claim extraction via PydanticAI structured output."""

from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel

from graphrag_core.schemas import Claim, Entity, GraphDelta, Relation
from graphrag_core.utils import stable_id

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------
# Intermediate models the LLM returns (no hashes required)
# ------------------------------------------------------------------


class _ExtractedEntity(BaseModel):
    name: str
    type: str = "UNKNOWN"
    aliases: list[str] = Field(default_factory=list)


class _ExtractedRelation(BaseModel):
    source: str  # entity name
    target: str  # entity name
    relation_type: str
    confidence: float = 1.0


class _ExtractedClaim(BaseModel):
    text: str
    entities: list[str] = Field(default_factory=list)  # entity names


class _ExtractionResult(BaseModel):
    """Structured extraction output from the LLM."""

    entities: list[_ExtractedEntity] = Field(default_factory=list)
    relations: list[_ExtractedRelation] = Field(default_factory=list)
    claims: list[_ExtractedClaim] = Field(default_factory=list)


# ------------------------------------------------------------------
# System prompt
# ------------------------------------------------------------------

_SYSTEM_PROMPT = """\
You are an expert knowledge-graph extraction agent.  Given a chunk of text,
extract **named entities**, **relationships** between entities, and **factual
claims**.

Rules:
- entity.name should be the canonical / most specific name (proper noun preferred).
- entity.type should be one of: PERSON, ORGANIZATION, TECHNOLOGY, CONCEPT, LOCATION, EVENT, OTHER.
- relation.source and relation.target must match entity names exactly.
- relation.relation_type: concise upper-case verb phrase (USES, PART_OF, CREATED_BY).
- claims are short declarative sentences that capture a single fact.
- Only output entities, relations, and claims that are **explicitly stated** in the text.
- If a text chunk contains no extractable knowledge, return empty lists.
- Do NOT invent information that is not present in the text.
"""

# ------------------------------------------------------------------
# Agent builder
# ------------------------------------------------------------------


def _build_agent(base_url: str, chat_model: str) -> Agent[None, _ExtractionResult]:
    model = OpenAIModel(
        model_name=chat_model,
        base_url=f"{base_url}/v1",
        api_key="ollama",  # Ollama does not require a real key
    )
    return Agent(
        model,
        result_type=_ExtractionResult,
        system_prompt=_SYSTEM_PROMPT,
        retries=2,
    )


# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------


def _entity_id(name: str) -> str:
    return stable_id("entity", name.strip().lower())


def _claim_id(text: str) -> str:
    return stable_id("claim", text.strip().lower())


def _resolve_entities(
    raw: list[_ExtractedEntity],
) -> dict[str, Entity]:
    """Deduplicate entities by lowercased name and return {name_lower: Entity}."""
    seen: dict[str, Entity] = {}
    for e in raw:
        key = e.name.strip().lower()
        if key in seen:
            # merge aliases
            existing = seen[key]
            merged_aliases = list(dict.fromkeys(existing.aliases + e.aliases))
            seen[key] = Entity(
                entity_id=existing.entity_id,
                name=existing.name,
                type=e.type if existing.type == "UNKNOWN" else existing.type,
                aliases=merged_aliases,
            )
        else:
            seen[key] = Entity(
                entity_id=_entity_id(e.name),
                name=e.name.strip(),
                type=e.type,
                aliases=e.aliases,
            )
    return seen


async def extract_graph_delta(
    text: str,
    tu_id: str,
    base_url: str,
    chat_model: str,
    *,
    _agent_cache: dict[str, Any] = {},  # noqa: B006 – intentional mutable default
) -> GraphDelta:
    """Run LLM extraction on *text* and return a validated `GraphDelta`.

    The agent is lazily created and cached for the lifetime of the process.
    """
    cache_key = f"{base_url}|{chat_model}"
    if cache_key not in _agent_cache:
        _agent_cache[cache_key] = _build_agent(base_url, chat_model)
    agent: Agent[None, _ExtractionResult] = _agent_cache[cache_key]

    try:
        result = await agent.run(text)
        extraction = result.data
    except Exception:
        logger.exception("Extraction failed for tu_id=%s – returning empty delta", tu_id)
        return GraphDelta()

    # --- resolve entities ---
    entity_map = _resolve_entities(extraction.entities)

    # --- build relations ---
    relations: list[Relation] = []
    for r in extraction.relations:
        src_key = r.source.strip().lower()
        tgt_key = r.target.strip().lower()
        if src_key in entity_map and tgt_key in entity_map:
            relations.append(
                Relation(
                    source_entity_id=entity_map[src_key].entity_id,
                    target_entity_id=entity_map[tgt_key].entity_id,
                    relation_type=r.relation_type.upper().replace(" ", "_"),
                    confidence=r.confidence,
                    evidence_tu_ids=[tu_id],
                )
            )

    # --- build claims ---
    claims: list[Claim] = []
    for c in extraction.claims:
        claim_entity_ids = [
            entity_map[n.strip().lower()].entity_id
            for n in c.entities
            if n.strip().lower() in entity_map
        ]
        claims.append(
            Claim(
                claim_id=_claim_id(c.text),
                text=c.text,
                entity_ids=claim_entity_ids,
            )
        )

    return GraphDelta(
        entities=list(entity_map.values()),
        relations=relations,
        claims=claims,
    )
