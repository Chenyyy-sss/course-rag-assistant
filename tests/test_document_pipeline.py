from pathlib import Path

import pytest

from app.core.document_loader import EmptyDocumentError, PageText, UnsupportedDocumentError, load_document
from app.core.splitter import split_pages


def test_markdown_loader_reads_utf8_and_sets_page_one(tmp_path: Path) -> None:
    path = tmp_path / "课程.md"
    path.write_text("# 第一章\n\n人工智能基础", encoding="utf-8")

    pages = load_document(path)

    assert pages == [PageText(text="# 第一章\n\n人工智能基础", page=1)]


def test_loader_rejects_unsupported_extension(tmp_path: Path) -> None:
    path = tmp_path / "课程.docx"
    path.write_bytes(b"not-a-docx")

    with pytest.raises(UnsupportedDocumentError, match="PDF"):
        load_document(path)


def test_loader_rejects_empty_document(tmp_path: Path) -> None:
    path = tmp_path / "empty.txt"
    path.write_text("   ", encoding="utf-8")

    with pytest.raises(EmptyDocumentError):
        load_document(path)


def test_splitter_preserves_page_and_sequential_chunk_index() -> None:
    pages = [PageText("第一段。" * 30, 1), PageText("第二页内容。" * 20, 2)]

    chunks = split_pages(pages, chunk_size=100, chunk_overlap=20)

    assert len(chunks) > 2
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].page == 1
    assert chunks[-1].page == 2


def test_splitter_rejects_overlap_not_smaller_than_chunk_size() -> None:
    with pytest.raises(ValueError, match="必须小于"):
        split_pages([PageText("内容", 1)], chunk_size=100, chunk_overlap=100)

