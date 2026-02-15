from __future__ import annotations

from typing import Any

import httpx

from graphrag_core.utils import retry_async


class OllamaClient:
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        embed_model: str = "nomic-embed-text",
        chat_model: str = "qwen3:8b",
        timeout: float = 120.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._embed_model = embed_model
        self._chat_model = chat_model
        self._timeout = timeout

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(f"{self._base_url}{path}", json=payload)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def embed(self, texts: list[str]) -> list[list[float]]:
        async def _do_embed() -> list[list[float]]:
            data = await self._post(
                "/api/embed",
                {"model": self._embed_model, "input": texts},
            )
            return data["embeddings"]  # type: ignore[no-any-return]

        return await retry_async(_do_embed, max_retries=3, backoff_base=1.0)

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        **kwargs: Any,
    ) -> str:
        async def _do_chat() -> str:
            payload: dict[str, Any] = {
                "model": model or self._chat_model,
                "messages": messages,
                "stream": False,
                **kwargs,
            }
            data = await self._post("/api/chat", payload)
            return data["message"]["content"]  # type: ignore[no-any-return]

        return await retry_async(_do_chat, max_retries=3, backoff_base=1.0)

    async def healthcheck(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False
