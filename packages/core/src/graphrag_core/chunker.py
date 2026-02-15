from __future__ import annotations

import re
from typing import Any

import yaml

from graphrag_core.schemas import TextUnit
from graphrag_core.utils import stable_id

_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_HEADING_RE = re.compile(r"^(#{1,6})\s+", re.MULTILINE)


def _approx_tokens(text: str) -> int:
    return max(len(text) // 4, 1)


def parse_markdown(raw: str) -> tuple[dict[str, Any], str]:
    match = _FRONTMATTER_RE.match(raw)
    if match:
        try:
            meta = yaml.safe_load(match.group(1)) or {}
        except yaml.YAMLError:
            meta = {}
        body = raw[match.end() :]
    else:
        meta = {}
        body = raw
    return meta, body


def _split_by_headings(body: str) -> list[tuple[int, str]]:
    positions: list[int] = [m.start() for m in _HEADING_RE.finditer(body)]
    if not positions or positions[0] != 0:
        positions.insert(0, 0)

    sections: list[tuple[int, str]] = []
    for i, start in enumerate(positions):
        end = positions[i + 1] if i + 1 < len(positions) else len(body)
        text = body[start:end].strip()
        if text:
            sections.append((start, text))
    return sections


def _split_section(
    text: str, base_offset: int, target_tokens: int, overlap_tokens: int
) -> list[tuple[int, int, str]]:
    if _approx_tokens(text) <= target_tokens:
        return [(base_offset, base_offset + len(text), text)]

    target_chars = target_tokens * 4
    overlap_chars = overlap_tokens * 4
    chunks: list[tuple[int, int, str]] = []
    pos = 0
    while pos < len(text):
        end = min(pos + target_chars, len(text))
        if end < len(text):
            nl = text.rfind("\n", pos, end)
            if nl > pos:
                end = nl + 1
        chunk = text[pos:end].strip()
        if chunk:
            chunks.append((base_offset + pos, base_offset + end, chunk))
        if end < len(text):
            next_pos = end - overlap_chars
            pos = max(next_pos, pos + 1)
        else:
            pos = end
    return chunks


def split_text_units(
    body: str,
    doc_id: str,
    target_tokens: int = 300,
    overlap_tokens: int = 50,
) -> list[TextUnit]:
    sections = _split_by_headings(body)
    units: list[TextUnit] = []
    idx = 0

    for section_offset, section_text in sections:
        chunks = _split_section(section_text, section_offset, target_tokens, overlap_tokens)
        for start, end, chunk_text in chunks:
            tu = TextUnit(
                tu_id=stable_id("tu", doc_id, str(idx)),
                doc_id=doc_id,
                idx=idx,
                text=chunk_text,
                start_offset=start,
                end_offset=end,
            )
            units.append(tu)
            idx += 1

    return units
