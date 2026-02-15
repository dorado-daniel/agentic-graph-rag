"""Answer generation via PydanticAI structured output."""

from __future__ import annotations

import logging
from typing import Any

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel

from graphrag_core.schemas import AnswerPayload, Citation, GraphSignals
from query_agent.retriever import RetrievalContext

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------
# System prompt
# ------------------------------------------------------------------

_SYSTEM_PROMPT = """\
You are a precise question-answering agent backed by a knowledge graph.

You will receive:
1. A user question.
2. A **context bundle** containing ranked text chunks, graph entities, and claims.

Rules:
- Base your answer ONLY on the provided context.  Never fabricate facts.
- If the context does not contain enough information, say so honestly.
- Include citations referencing the chunk doc_id and tu_id.
- Provide a confidence score (0.0-1.0) reflecting how well the context supports it.
- List the entity names and relation descriptions that were relevant.
- Keep the answer clear and concise.
"""

# ------------------------------------------------------------------
# Agent builder
# ------------------------------------------------------------------


def _build_agent(base_url: str, chat_model: str) -> Agent[None, AnswerPayload]:
    model = OpenAIModel(
        model_name=chat_model,
        base_url=f"{base_url}/v1",
        api_key="ollama",
    )
    return Agent(
        model,
        result_type=AnswerPayload,
        system_prompt=_SYSTEM_PROMPT,
        retries=2,
    )


# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------


async def generate_answer(
    question: str,
    context: RetrievalContext,
    base_url: str,
    chat_model: str,
    *,
    _agent_cache: dict[str, Any] = {},  # noqa: B006
) -> AnswerPayload:
    """Generate a structured answer for *question* given retrieval *context*."""

    if not context.text_units:
        return AnswerPayload(
            answer="I could not find any relevant information to answer your question.",
            confidence=0.0,
        )

    cache_key = f"{base_url}|{chat_model}"
    if cache_key not in _agent_cache:
        _agent_cache[cache_key] = _build_agent(base_url, chat_model)
    agent: Agent[None, AnswerPayload] = _agent_cache[cache_key]

    prompt = f"Question: {question}\n\nContext:\n{context.as_prompt_context()}"

    try:
        result = await agent.run(prompt)
        payload = result.data
    except Exception:
        logger.exception("Generation failed – building fallback answer")
        # Fallback: return raw chunks as the answer
        top_text = context.text_units[0][0].text if context.text_units else ""
        payload = AnswerPayload(
            answer=f"(generation error) Top chunk: {top_text[:500]}",
            confidence=0.0,
        )

    # Enrich citations from retrieval context if the LLM didn't provide them
    if not payload.citations and context.text_units:
        payload = AnswerPayload(
            answer=payload.answer,
            citations=[
                Citation(doc_id=tu.doc_id, tu_id=tu.tu_id, excerpt=tu.text[:200])
                for tu, _ in context.text_units[:5]
            ],
            graph_signals=GraphSignals(
                entities=[e.name for e in context.entities[:20]],
                relations=[],
            ),
            confidence=payload.confidence,
        )

    return payload
