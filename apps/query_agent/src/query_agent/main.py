"""Query-agent FastAPI application + MCP server.

Pipeline: embed question -> vector search -> graph expansion -> generate answer.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from graphrag_core.config import get_settings
from graphrag_core.db.client import Neo4jClient
from graphrag_core.ollama_client import OllamaClient
from graphrag_core.schemas import AnswerPayload
from query_agent.generator import generate_answer
from query_agent.mcp_server import mcp_server, set_query_fn
from query_agent.retriever import retrieve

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
# Core query function (shared between HTTP and MCP)
# ------------------------------------------------------------------


async def _run_query(question: str, doc_ids: list[str] | None = None) -> AnswerPayload:
    settings = get_settings()
    ollama = _ollama()
    client = _neo4j()

    # 1. Embed the question
    embeddings = await ollama.embed([question])
    query_embedding = embeddings[0]

    # 2. Retrieve context (vector search + graph expansion)
    filters = {"doc_ids": doc_ids} if doc_ids else None
    context = await retrieve(
        client,
        query_embedding,
        k=settings.vector_search_k,
        hops=settings.graph_expansion_hops,
        filters=filters,
    )

    # 3. Generate answer
    return await generate_answer(
        question,
        context,
        base_url=settings.ollama_base_url,
        chat_model=settings.ollama_chat_model,
    )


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

    # Wire up the MCP server
    set_query_fn(_run_query)

    logger.info("query-agent started")
    yield

    await neo4j.__aexit__(None, None, None)
    logger.info("query-agent stopped")


# ------------------------------------------------------------------
# App
# ------------------------------------------------------------------

app = FastAPI(title="query-agent", lifespan=_lifespan)

# Mount MCP SSE endpoint so LLM clients can connect at /mcp
try:
    mcp_app = mcp_server.sse_app()
    app.mount("/mcp", mcp_app)
    logger.info("MCP SSE endpoint mounted at /mcp")
except Exception:
    logger.warning("Could not mount MCP SSE endpoint – MCP will be unavailable via HTTP")


# ------------------------------------------------------------------
# Request / response models
# ------------------------------------------------------------------


class QueryRequest(BaseModel):
    question: str
    doc_ids: list[str] | None = Field(
        default=None,
        description="Optional list of document IDs to restrict the search to.",
    )


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=AnswerPayload)
async def query(req: QueryRequest) -> AnswerPayload:
    return await _run_query(req.question, doc_ids=req.doc_ids)
