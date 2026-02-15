"""Ingest-agent FastAPI application.

Pipeline: receive markdown -> parse -> chunk -> embed -> extract -> write to Neo4j.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from graphrag_core.chunker import parse_markdown, split_text_units
from graphrag_core.config import get_settings
from graphrag_core.db.client import Neo4jClient
from graphrag_core.ollama_client import OllamaClient
from graphrag_core.schemas import DocumentMeta, TextUnit
from graphrag_core.utils import content_hash, sanitize_markdown, stable_id
from ingest_agent.extract import extract_graph_delta
from ingest_agent.graph_writer import write_full_ingestion

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------
# Shared state
# ------------------------------------------------------------------

_state: dict[str, Any] = {}


def _neo4j() -> Neo4jClient:
    return _state["neo4j"]


def _ollama() -> OllamaClient:
    return _state["ollama"]


# ------------------------------------------------------------------
# Lifespan
# ------------------------------------------------------------------


@asynccontextmanager
async def _lifespan(app: FastAPI):  # noqa: ARG001
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    neo4j = Neo4jClient(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password.get_secret_value(),
        database=settings.neo4j_database,
    )
    await neo4j.__aenter__()
    _state["neo4j"] = neo4j

    _state["ollama"] = OllamaClient(
        base_url=settings.ollama_base_url,
        embed_model=settings.ollama_embed_model,
        chat_model=settings.ollama_chat_model,
    )

    logger.info("ingest-agent started")
    yield

    await neo4j.__aexit__(None, None, None)
    logger.info("ingest-agent stopped")


# ------------------------------------------------------------------
# App
# ------------------------------------------------------------------

app = FastAPI(title="ingest-agent", lifespan=_lifespan)


# ------------------------------------------------------------------
# Request / response models
# ------------------------------------------------------------------


class IngestRequest(BaseModel):
    path: str
    content: str
    metadata: dict[str, str] = Field(default_factory=dict)


class IngestResponse(BaseModel):
    doc_id: str
    text_units: int
    entities: int
    relations: int
    claims: int


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
async def ingest(req: IngestRequest) -> IngestResponse:
    settings = get_settings()

    # 1. Sanitize
    raw = sanitize_markdown(req.content)

    # 2. Parse frontmatter
    frontmatter, body = parse_markdown(raw)
    if not body.strip():
        raise HTTPException(status_code=400, detail="Empty document body after parsing")

    # 3. Build document metadata
    doc_id = stable_id("doc", req.path)
    doc = DocumentMeta(
        doc_id=doc_id,
        path=req.path,
        title=frontmatter.get("title", req.path),
        hash=content_hash(raw),
        created_at=frontmatter.get("date", ""),
        metadata=req.metadata,
    )

    # 4. Split into text units
    text_units = split_text_units(
        body,
        doc_id,
        target_tokens=settings.chunk_target_tokens,
        overlap_tokens=settings.chunk_overlap_tokens,
    )

    # 5. Embed all text units
    texts = [tu.text for tu in text_units]
    embeddings = await _embed_batch(texts)
    text_units = _attach_embeddings(text_units, embeddings)

    # 6. Extract entities / relations / claims per text unit
    deltas = await asyncio.gather(
        *(
            extract_graph_delta(
                tu.text,
                tu.tu_id,
                base_url=settings.ollama_base_url,
                chat_model=settings.ollama_chat_model,
            )
            for tu in text_units
        )
    )

    # 7. Write everything to Neo4j
    await write_full_ingestion(_neo4j(), doc, text_units, list(deltas))

    return IngestResponse(
        doc_id=doc_id,
        text_units=len(text_units),
        entities=sum(len(d.entities) for d in deltas),
        relations=sum(len(d.relations) for d in deltas),
        claims=sum(len(d.claims) for d in deltas),
    )


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

_EMBED_BATCH_SIZE = 32


async def _embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed texts in batches via Ollama."""
    ollama = _ollama()
    all_embeddings: list[list[float]] = []
    for i in range(0, len(texts), _EMBED_BATCH_SIZE):
        batch = texts[i : i + _EMBED_BATCH_SIZE]
        embs = await ollama.embed(batch)
        all_embeddings.extend(embs)
    return all_embeddings


def _attach_embeddings(text_units: list[TextUnit], embeddings: list[list[float]]) -> list[TextUnit]:
    """Return new TextUnit instances with embeddings attached."""
    return [
        TextUnit(
            tu_id=tu.tu_id,
            doc_id=tu.doc_id,
            idx=tu.idx,
            text=tu.text,
            start_offset=tu.start_offset,
            end_offset=tu.end_offset,
            embedding=emb,
        )
        for tu, emb in zip(text_units, embeddings, strict=True)
    ]
