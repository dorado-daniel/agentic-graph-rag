from graphrag_core.chunker import parse_markdown, split_text_units


class TestParseMarkdown:
    def test_extracts_frontmatter(self, sample_markdown: str) -> None:
        meta, body = parse_markdown(sample_markdown)
        assert meta["title"] == "Test Document"
        assert "tags" in meta
        assert "---" not in body.split("\n")[0]

    def test_no_frontmatter(self, sample_markdown_no_frontmatter: str) -> None:
        meta, body = parse_markdown(sample_markdown_no_frontmatter)
        assert meta == {}
        assert body.startswith("# Simple Document")

    def test_empty_input(self) -> None:
        meta, body = parse_markdown("")
        assert meta == {}
        assert body == ""

    def test_invalid_yaml_frontmatter(self) -> None:
        raw = "---\n: [invalid yaml\n---\nBody text."
        meta, body = parse_markdown(raw)
        assert meta == {}
        assert body == "Body text."


class TestSplitTextUnits:
    def test_deterministic(self, sample_markdown: str) -> None:
        _, body = parse_markdown(sample_markdown)
        units_a = split_text_units(body, "doc-1")
        units_b = split_text_units(body, "doc-1")
        assert len(units_a) == len(units_b)
        for a, b in zip(units_a, units_b, strict=True):
            assert a.tu_id == b.tu_id
            assert a.text == b.text
            assert a.idx == b.idx

    def test_heading_aware(self, sample_markdown: str) -> None:
        _, body = parse_markdown(sample_markdown)
        units = split_text_units(body, "doc-1", target_tokens=5000)
        texts = [u.text for u in units]
        heading_starts = [t for t in texts if t.startswith("#")]
        assert len(heading_starts) >= 1

    def test_indexes_sequential(self, sample_markdown: str) -> None:
        _, body = parse_markdown(sample_markdown)
        units = split_text_units(body, "doc-1")
        for i, u in enumerate(units):
            assert u.idx == i

    def test_offsets_valid(self, sample_markdown: str) -> None:
        _, body = parse_markdown(sample_markdown)
        units = split_text_units(body, "doc-1")
        for u in units:
            assert u.start_offset >= 0
            assert u.end_offset > u.start_offset

    def test_empty_body(self) -> None:
        units = split_text_units("", "doc-empty")
        assert units == []

    def test_small_target_creates_multiple(self, sample_markdown: str) -> None:
        _, body = parse_markdown(sample_markdown)
        units = split_text_units(body, "doc-1", target_tokens=20, overlap_tokens=5)
        assert len(units) > 1

    def test_different_doc_id_different_tu_ids(self, sample_markdown: str) -> None:
        _, body = parse_markdown(sample_markdown)
        units_a = split_text_units(body, "doc-a")
        units_b = split_text_units(body, "doc-b")
        ids_a = {u.tu_id for u in units_a}
        ids_b = {u.tu_id for u in units_b}
        assert ids_a.isdisjoint(ids_b)
