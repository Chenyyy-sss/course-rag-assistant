from __future__ import annotations

from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.document_loader import PageText


CHINESE_AWARE_SEPARATORS = [
    "\n\n",
    "\n",
    "。",
    "！",
    "？",
    ";",
    "；",
    ".",
    "，",
    ",",
    " ",
    "",
]


@dataclass(frozen=True)
class TextChunk:
    text: str
    page: int
    chunk_index: int


def split_pages(
    pages: list[PageText], *, chunk_size: int, chunk_overlap: int
) -> list[TextChunk]:
    """Split extracted pages while preserving page-level citation metadata."""

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap 必须小于 chunk_size")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=CHINESE_AWARE_SEPARATORS,
        length_function=len,
        is_separator_regex=False,
    )
    chunks: list[TextChunk] = []
    index = 0
    for page in pages:
        for text in splitter.split_text(page.text):
            clean = text.strip()
            if clean:
                chunks.append(TextChunk(text=clean, page=page.page, chunk_index=index))
                index += 1
    return chunks

