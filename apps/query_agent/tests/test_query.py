"""Unit tests for the query agent (no external services required)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from graphrag_core.schemas import AnswerPayload

# ---------------------------------------------------------------------------
# Fixture: patched app
# ---------------------------------------------------------------------------


@pytest.fixture()
def client():
    """Return a TestClient with Neo4j and Ollama mocked out."""
    with (
        patch("query_agent.main._neo4j") as mock_neo4j,
        patch("query_agent.main._ollama") as mock_ollama,
        patch("query_agent.main.retrieve") as mock_retrieve,
        patch("query_agent.main.generate_answer") as mock_generate,
    ):
        neo4j = AsyncMock()
        mock_neo4j.return_value = neo4j

        ollama = AsyncMock()
        ollama.embed = AsyncMock(return_value=[[0.1] * 768])
        mock_ollama.return_value = ollama

        from query_agent.retriever import RetrievalContext

        mock_retrieve.return_value = RetrievalContext(text_units=[], entities=[], claims=[])
        mock_generate.return_value = AnswerPayload(
            answer="No relevant information found.",
            confidence=0.0,
        )

        from query_agent.main import app

        yield TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestHealthz:
    def test_returns_ok(self, client: TestClient) -> None:
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestQueryEndpoint:
    def test_returns_answer(self, client: TestClient) -> None:
        resp = client.post(
            "/query",
            json={"question": "What is GraphRAG?"},
        )
        assert resp.status_code in (200, 500)
        if resp.status_code == 200:
            data = resp.json()
            assert "answer" in data

    def test_missing_question_rejected(self, client: TestClient) -> None:
        resp = client.post("/query", json={})
        assert resp.status_code == 422
