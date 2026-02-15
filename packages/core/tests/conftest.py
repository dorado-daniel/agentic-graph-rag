import pytest

from graphrag_core.schemas import Claim, DocumentMeta, Entity, Relation, TextUnit

SAMPLE_MARKDOWN = """\
---
title: Test Document
tags: [test, sample]
---

# Introduction

This is the introduction section with some content about testing.
It has multiple lines and discusses various topics.

## Details

Here are the details of the test document.
This section covers entity extraction and graph construction.

### Sub-details

A deeper section with more specific information about claims and relations.
"""

SAMPLE_MARKDOWN_NO_FRONTMATTER = """\
# Simple Document

Just a plain markdown document with no frontmatter.

## Section Two

More content here.
"""


@pytest.fixture
def sample_markdown() -> str:
    return SAMPLE_MARKDOWN


@pytest.fixture
def sample_markdown_no_frontmatter() -> str:
    return SAMPLE_MARKDOWN_NO_FRONTMATTER


@pytest.fixture
def sample_doc() -> DocumentMeta:
    return DocumentMeta(
        doc_id="doc-001",
        path="test.md",
        title="Test Document",
        hash="abc123",
        created_at="2025-01-01T00:00:00Z",
    )


@pytest.fixture
def sample_textunit() -> TextUnit:
    return TextUnit(
        tu_id="tu-001",
        doc_id="doc-001",
        idx=0,
        text="This is a test text unit.",
        start_offset=0,
        end_offset=25,
        embedding=[0.1] * 768,
    )


@pytest.fixture
def sample_entity() -> Entity:
    return Entity(
        entity_id="ent-001",
        name="GraphRAG",
        type="TECHNOLOGY",
        aliases=["Graph RAG", "graph-rag"],
    )


@pytest.fixture
def sample_relation() -> Relation:
    return Relation(
        source_entity_id="ent-001",
        target_entity_id="ent-002",
        relation_type="USES",
        confidence=0.9,
        evidence_tu_ids=["tu-001"],
    )


@pytest.fixture
def sample_claim() -> Claim:
    return Claim(
        claim_id="claim-001",
        text="GraphRAG improves retrieval accuracy.",
        confidence=0.85,
        entity_ids=["ent-001"],
    )
