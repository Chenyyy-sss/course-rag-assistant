from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from app.config import Settings
from app.core.answer_generator import AnswerGenerator
from app.core.document_loader import SUPPORTED_SUFFIXES, load_document
from app.core.splitter import split_pages
from app.core.vector_store import ChromaVectorStore, SearchHit
from app.models import DocumentSummary, QueryResponse, SourceReference, UploadResponse


class UploadValidationError(ValueError):
    pass


@dataclass(frozen=True)
class QueryResult:
    answer: str
    hits: Sequence[SearchHit]


def safe_filename(filename: str) -> str:
    name = Path(filename).name.strip().replace("\x00", "")
    if not name:
        raise UploadValidationError("文件名不能为空")
    return name


class RAGService:
    def __init__(
        self,
        settings: Settings,
        store: ChromaVectorStore,
        generator: AnswerGenerator,
    ) -> None:
        self.settings = settings
        self.store = store
        self.generator = generator

    def ingest_bytes(self, filename: str, content: bytes, content_type: str) -> UploadResponse:
        clean_name = safe_filename(filename)
        suffix = Path(clean_name).suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            raise UploadValidationError("仅支持 PDF、Markdown 和 TXT 文件")
        if not content:
            raise UploadValidationError("上传文件为空")
        if len(content) > self.settings.max_upload_mb * 1024 * 1024:
            raise UploadValidationError(f"文件不能超过 {self.settings.max_upload_mb} MB")

        digest = hashlib.sha256(content).hexdigest()
        document_id = digest[:16]
        if self.store.has_document(document_id):
            return UploadResponse(
                document_id=document_id,
                filename=clean_name,
                chunks=self.store.document_chunk_count(document_id),
                duplicate=True,
                message="该文件已存在，未重复建立索引",
            )

        self.settings.ensure_directories()
        stored_path = self.settings.upload_dir / f"{document_id}-{clean_name}"
        stored_path.write_bytes(content)
        try:
            pages = load_document(stored_path)
            chunks = split_pages(
                pages,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
            )
            indexed_at = datetime.now(timezone.utc).isoformat()
            self.store.upsert_chunks(
                document_id,
                chunks,
                {
                    "filename": clean_name,
                    "content_type": content_type or "application/octet-stream",
                    "file_hash": digest,
                    "indexed_at": indexed_at,
                },
            )
        except Exception:
            stored_path.unlink(missing_ok=True)
            raise

        return UploadResponse(
            document_id=document_id,
            filename=clean_name,
            chunks=len(chunks),
            duplicate=False,
            message="文档解析、切分并建立向量索引成功",
        )

    def query(self, question: str, top_k: int) -> QueryResponse:
        hits = self.store.search(question.strip(), top_k)
        answer = self.generator.generate(question, hits)
        sources = [
            SourceReference(
                rank=index,
                filename=str(hit.metadata.get("filename", "未知文件")),
                page=int(hit.metadata.get("page", 1)),
                chunk_index=int(hit.metadata.get("chunk_index", 0)),
                score=hit.score,
                excerpt=hit.text,
            )
            for index, hit in enumerate(hits, start=1)
        ]
        return QueryResponse(answer=answer, sources=sources, provider=self.generator.name)

    def list_documents(self) -> list[DocumentSummary]:
        return [DocumentSummary(**item) for item in self.store.list_documents()]

    def delete_document(self, document_id: str) -> int:
        deleted = self.store.delete_document(document_id)
        for file_path in self.settings.upload_dir.glob(f"{document_id}-*"):
            file_path.unlink(missing_ok=True)
        return deleted

