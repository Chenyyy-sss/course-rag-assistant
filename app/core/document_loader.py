from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


SUPPORTED_SUFFIXES = {".pdf", ".md", ".markdown", ".txt"}


class DocumentLoadError(ValueError):
    """Base error for user-provided documents."""


class UnsupportedDocumentError(DocumentLoadError):
    pass


class EmptyDocumentError(DocumentLoadError):
    pass


@dataclass(frozen=True)
class PageText:
    text: str
    page: int


def load_document(path: Path) -> list[PageText]:
    """Extract page-aware text from PDF, Markdown, or plain text."""

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise UnsupportedDocumentError("仅支持 PDF、Markdown 和 TXT 文件")

    if suffix == ".pdf":
        try:
            reader = PdfReader(str(path))
            pages = [
                PageText(text=(page.extract_text() or "").strip(), page=index)
                for index, page in enumerate(reader.pages, start=1)
            ]
        except Exception as exc:  # pypdf exposes several parser-specific errors
            raise DocumentLoadError(f"PDF 解析失败：{exc}") from exc
    else:
        try:
            text = path.read_text(encoding="utf-8-sig").strip()
        except UnicodeDecodeError as exc:
            raise DocumentLoadError("文本文件必须使用 UTF-8 编码") from exc
        pages = [PageText(text=text, page=1)]

    pages = [page for page in pages if page.text]
    if not pages:
        raise EmptyDocumentError("文件中没有可检索的文本内容")
    return pages

