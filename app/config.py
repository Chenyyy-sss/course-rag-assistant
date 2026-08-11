from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Application settings; all writable defaults stay inside the project."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_prefix="RAG_",
        extra="ignore",
    )

    app_name: str = "课程资料智能问答系统"
    data_dir: Path = PROJECT_ROOT / "data"
    embedding_provider: str = "sentence_transformers"
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    llm_provider: str = "extractive"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4.1-mini"
    chunk_size: int = Field(default=500, ge=100, le=3000)
    chunk_overlap: int = Field(default=80, ge=0, le=500)
    top_k_default: int = Field(default=4, ge=1, le=10)
    max_upload_mb: int = Field(default=20, ge=1, le=100)

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def cache_dir(self) -> Path:
        return PROJECT_ROOT / ".cache"

    @property
    def static_dir(self) -> Path:
        return PROJECT_ROOT / "app" / "static"

    def ensure_directories(self) -> None:
        for directory in (self.data_dir, self.upload_dir, self.chroma_dir, self.cache_dir):
            directory.mkdir(parents=True, exist_ok=True)

