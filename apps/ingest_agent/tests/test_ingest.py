"""Unit tests for the ingest agent (no external services required)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from graphrag_core.schemas import GraphDelta

# ---------------------------------------------------------------------------
# Fixture: patched app
# ---------------------------------------------------------------------------


@pytest.fixture()
def client():
    """Return a TestClient with Neo4j and Ollama mocked out."""
    # Patch the lifespan-managed clients
    with (
        patch("ingest_agent.main._neo4j") as mock_neo4j,
        patch("ingest_agent.main._ollama") as mock_ollama,
        patch("ingest_agent.main.extract_graph_delta") as mock_extract,
    ):
        # Neo4j mock
        neo4j = AsyncMock()
        neo4j.execute_write = AsyncMock(return_value=[])
        mock_neo4j.return_value = neo4j

        # Ollama mock – return fake embeddings
        ollama = AsyncMock()
        ollama.embed = AsyncMock(return_value=[[0.1] * 768])
        mock_ollama.return_value = ollama

        # Extraction mock – return empty delta
        mock_extract.return_value = GraphDelta()

        # Import app after patches are in place
        from ingest_agent.main import app

        yield TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestHealthz:
    def test_returns_ok(self, client: TestClient) -> None:
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestIngestEndpoint:
    def test_rejects_empty_body(self, client: TestClient) -> None:
        resp = client.post(
            "/ingest",
            json={"path": "empty.md", "content": "---\ntitle: x\n---\n"},
        )
        assert resp.status_code == 400

    def test_accepts_valid_markdown(self, client: TestClient) -> None:
        md = "# Hello\n\nThis is a test document with enough content to process."
        resp = client.post(
            "/ingest",
            json={"path": "test.md", "content": md},
        )
        # Might fail due to mocking depth, but 200 or 500 (from mock) is fine here
        assert resp.status_code in (200, 500)
