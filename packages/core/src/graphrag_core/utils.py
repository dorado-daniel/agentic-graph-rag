from __future__ import annotations

import asyncio
import hashlib
import re
from collections.abc import Awaitable, Callable

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_INJECTION_RE = re.compile(
    r"(ignore\s+(previous|above|all)\s+instructions"
    r"|you\s+are\s+now"
    r"|system\s*:\s*"
    r"|<\s*script)",
    re.IGNORECASE,
)


def stable_id(namespace: str, *parts: str) -> str:
    raw = "|".join([namespace, *parts])
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


async def retry_async[T](
    fn: Callable[..., Awaitable[T]],
    *args: object,
    max_retries: int = 3,
    backoff_base: float = 1.0,
) -> T:
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return await fn(*args)
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < max_retries:
                await asyncio.sleep(backoff_base * (2**attempt))
    raise last_exc  # type: ignore[misc]


def sanitize_markdown(text: str) -> str:
    cleaned = _HTML_TAG_RE.sub("", text)
    cleaned = _INJECTION_RE.sub("[FILTERED]", cleaned)
    return cleaned
