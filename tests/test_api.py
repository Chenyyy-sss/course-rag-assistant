from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.core.answer_generator import ExtractiveAnswerGenerator
from app.core.embeddings import HashEmbeddingProvider
from app.core.rag_service import RAGService
from app.core.vector_store import ChromaVectorStore
from app.main import create_app


def make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        data_dir=tmp_path / "data",
        embedding_provider="hash",
        llm_provider="extractive",
        chunk_size=100,
        chunk_overlap=20,
    )
    settings.ensure_directories()
    service = RAGService(
        settings,
        ChromaVectorStore(tmp_path / "chroma", HashEmbeddingProvider()),
        ExtractiveAnswerGenerator(),
    )
    return TestClient(create_app(settings, service))


def test_api_document_and_query_flow(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    upload = client.post(
        "/api/documents/upload",
        files={"file": ("课程.md", "课程项目占总成绩的百分之三十。", "text/markdown")},
    )
    assert upload.status_code == 200
    document_id = upload.json()["document_id"]

    documents = client.get("/api/documents")
    assert documents.status_code == 200
    assert documents.json()[0]["filename"] == "课程.md"

    query = client.post("/api/query", json={"question": "课程项目占比？", "top_k": 3})
    assert query.status_code == 200
    assert query.json()["sources"][0]["page"] == 1

    delete = client.delete(f"/api/documents/{document_id}")
    assert delete.status_code == 200
    assert delete.json()["deleted_chunks"] >= 1


def test_api_rejects_unsupported_file(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    response = client.post(
        "/api/documents/upload",
        files={"file": ("课程.exe", b"bad", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "仅支持" in response.json()["detail"]

