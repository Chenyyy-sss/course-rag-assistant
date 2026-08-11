from pathlib import Path

from app.config import Settings
from app.core.answer_generator import ExtractiveAnswerGenerator
from app.core.embeddings import HashEmbeddingProvider
from app.core.rag_service import RAGService
from app.core.vector_store import ChromaVectorStore


def make_service(tmp_path: Path) -> RAGService:
    settings = Settings(
        data_dir=tmp_path / "data",
        embedding_provider="hash",
        llm_provider="extractive",
        chunk_size=100,
        chunk_overlap=20,
    )
    settings.ensure_directories()
    store = ChromaVectorStore(tmp_path / "chroma", HashEmbeddingProvider())
    return RAGService(settings, store, ExtractiveAnswerGenerator())


def test_ingest_query_list_and_delete_round_trip(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    content = "课程考核包括平时作业百分之二十，课程项目百分之三十，期末考试百分之五十。".encode()

    uploaded = service.ingest_bytes("课程说明.md", content, "text/markdown")
    response = service.query("课程项目占比是多少？", top_k=3)
    documents = service.list_documents()
    deleted = service.delete_document(uploaded.document_id)

    assert uploaded.duplicate is False
    assert uploaded.chunks >= 1
    assert response.sources[0].filename == "课程说明.md"
    assert "[1]" in response.answer
    assert documents[0].document_id == uploaded.document_id
    assert deleted == uploaded.chunks
    assert service.list_documents() == []


def test_duplicate_content_is_not_indexed_twice(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    content = "同一份课程资料不能重复建立索引。".encode()

    first = service.ingest_bytes("first.md", content, "text/markdown")
    second = service.ingest_bytes("renamed.md", content, "text/markdown")

    assert second.duplicate is True
    assert second.document_id == first.document_id
    assert service.store.count() == first.chunks

