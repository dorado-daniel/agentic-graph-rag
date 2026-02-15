"""MCP server exposing GraphRAG query as a tool."""

from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

# The FastMCP instance.  Tools are registered below; the actual query
# implementation is injected at startup via `set_query_fn`.
mcp_server = FastMCP("graphrag-query")

# Late-bound query function (set by main.py during lifespan)
_query_fn = None


def set_query_fn(fn):  # noqa: ANN001, ANN201
    """Inject the async query function so the MCP tool can call it."""
    global _query_fn  # noqa: PLW0603
    _query_fn = fn


@mcp_server.tool()
async def graphrag_query(question: str) -> str:
    """Query the GraphRAG knowledge base and get a cited answer.

    Args:
        question: The natural-language question to answer.

    Returns:
        A JSON string with answer, citations, graph signals, and confidence.
    """
    if _query_fn is None:
        return '{"error": "Query function not initialised"}'
    payload = await _query_fn(question)
    return payload.model_dump_json(indent=2)


@mcp_server.tool()
async def graphrag_health() -> str:
    """Check whether the GraphRAG query service is healthy."""
    return '{"status": "ok"}'
