from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import chromadb

from app.core.embeddings import EmbeddingProvider
from app.core.splitter import TextChunk


@dataclass(frozen=True)
class SearchHit:
    text: str
    score: float
    metadata: dict[str, Any]


class ChromaVectorStore:
    """Thin Chroma adapter that keeps embedding and metadata behavior explicit."""

    def __init__(
        self,
        path: Path | None,
        embedding: EmbeddingProvider,
        collection_name: str = "course_materials",
    ) -> None:
        self.embedding = embedding
        self.client = chromadb.PersistentClient(path=str(path)) if path else chromadb.Client()
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(
        self,
        document_id: str,
        chunks: Sequence[TextChunk],
        base_metadata: dict[str, str],
    ) -> None:
        if not chunks:
            return
        documents = [chunk.text for chunk in chunks]
        metadatas = [
            {
                **base_metadata,
                "document_id": document_id,
                "page": chunk.page,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ]
        self.collection.upsert(
            ids=[f"{document_id}:{chunk.chunk_index}" for chunk in chunks],
            embeddings=self.embedding.embed_documents(documents),
            documents=documents,
            metadatas=metadatas,
        )

    def search(self, question: str, top_k: int) -> list[SearchHit]:
        if self.collection.count() == 0:
            return []
        count = min(top_k, self.collection.count())
        result = self.collection.query(
            query_embeddings=[self.embedding.embed_query(question)],
            n_results=count,
            include=["documents", "metadatas", "distances"],
        )
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        return [
            SearchHit(
                text=text,
                score=round(max(0.0, min(1.0, 1.0 - float(distance))), 4),
                metadata=dict(metadata or {}),
            )
            for text, metadata, distance in zip(documents, metadatas, distances)
        ]

    def has_document(self, document_id: str) -> bool:
        result = self.collection.get(
            where={"document_id": document_id}, limit=1, include=["metadatas"]
        )
        return bool(result.get("ids"))

    def document_chunk_count(self, document_id: str) -> int:
        result = self.collection.get(
            where={"document_id": document_id}, include=["metadatas"]
        )
        return len(result.get("ids") or [])

    def delete_document(self, document_id: str) -> int:
        count = self.document_chunk_count(document_id)
        if count:
            self.collection.delete(where={"document_id": document_id})
        return count

    def list_documents(self) -> list[dict[str, Any]]:
        result = self.collection.get(include=["metadatas"])
        grouped: dict[str, dict[str, Any]] = {}
        for metadata in result.get("metadatas") or []:
            if not metadata:
                continue
            document_id = str(metadata["document_id"])
            if document_id not in grouped:
                grouped[document_id] = {
                    "document_id": document_id,
                    "filename": str(metadata.get("filename", "未知文件")),
                    "chunks": 0,
                    "indexed_at": str(metadata.get("indexed_at", "")),
                    "content_type": str(metadata.get("content_type", "")),
                }
            grouped[document_id]["chunks"] += 1
        return sorted(grouped.values(), key=lambda item: item["indexed_at"], reverse=True)

    def count(self) -> int:
        return self.collection.count()

