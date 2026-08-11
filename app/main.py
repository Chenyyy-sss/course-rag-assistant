from __future__ import annotations

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings
from app.core.answer_generator import AnswerGenerationError, create_answer_generator
from app.core.document_loader import DocumentLoadError
from app.core.embeddings import create_embedding_provider
from app.core.rag_service import RAGService, UploadValidationError
from app.core.vector_store import ChromaVectorStore
from app.models import (
    DeleteResponse,
    DocumentSummary,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    UploadResponse,
)


def build_service(settings: Settings) -> RAGService:
    settings.ensure_directories()
    embedding = create_embedding_provider(
        settings.embedding_provider,
        model_name=settings.embedding_model,
        cache_dir=settings.cache_dir,
    )
    store = ChromaVectorStore(settings.chroma_dir, embedding)
    generator = create_answer_generator(
        settings.llm_provider,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
    )
    return RAGService(settings, store, generator)


def get_service(request: Request) -> RAGService:
    service = request.app.state.rag_service
    if service is None:
        service = build_service(request.app.state.settings)
        request.app.state.rag_service = service
    return service


def create_app(settings: Settings | None = None, service: RAGService | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="支持引用溯源的课程资料 RAG 问答系统",
    )
    app.state.settings = settings
    app.state.rag_service = service
    app.mount("/static", StaticFiles(directory=settings.static_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(settings.static_dir / "index.html")

    @app.get("/api/health", response_model=HealthResponse)
    async def health(rag: RAGService = Depends(get_service)) -> HealthResponse:
        return HealthResponse(
            status="ok",
            embedding_provider=settings.embedding_provider,
            llm_provider=settings.llm_provider,
            indexed_chunks=rag.store.count(),
        )

    @app.post("/api/documents/upload", response_model=UploadResponse)
    async def upload_document(
        file: UploadFile = File(...), rag: RAGService = Depends(get_service)
    ) -> UploadResponse:
        content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
        try:
            return await run_in_threadpool(
                rag.ingest_bytes,
                file.filename or "",
                content,
                file.content_type or "application/octet-stream",
            )
        except (UploadValidationError, DocumentLoadError) as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @app.get("/api/documents", response_model=list[DocumentSummary])
    async def list_documents(rag: RAGService = Depends(get_service)) -> list[DocumentSummary]:
        return await run_in_threadpool(rag.list_documents)

    @app.delete("/api/documents/{document_id}", response_model=DeleteResponse)
    async def delete_document(
        document_id: str, rag: RAGService = Depends(get_service)
    ) -> DeleteResponse:
        deleted = await run_in_threadpool(rag.delete_document, document_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")
        return DeleteResponse(document_id=document_id, deleted_chunks=deleted)

    @app.post("/api/query", response_model=QueryResponse)
    async def query(request: QueryRequest, rag: RAGService = Depends(get_service)) -> QueryResponse:
        try:
            return await run_in_threadpool(rag.query, request.question, request.top_k)
        except AnswerGenerationError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return app


app = create_app()

