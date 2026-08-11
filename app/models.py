from __future__ import annotations

from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    rank: int
    filename: str
    page: int
    chunk_index: int
    score: float
    excerpt: str


class QueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=10)


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceReference]
    provider: str


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    chunks: int
    duplicate: bool
    message: str


class DocumentSummary(BaseModel):
    document_id: str
    filename: str
    chunks: int
    indexed_at: str
    content_type: str


class DeleteResponse(BaseModel):
    document_id: str
    deleted_chunks: int


class HealthResponse(BaseModel):
    status: str
    embedding_provider: str
    llm_provider: str
    indexed_chunks: int

