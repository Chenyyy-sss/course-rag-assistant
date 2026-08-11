from __future__ import annotations

import hashlib
import math
import os
import re
from pathlib import Path
from typing import Protocol, Sequence


class EmbeddingProvider(Protocol):
    name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class HashEmbeddingProvider:
    """Small deterministic fallback used for tests and offline demonstrations."""

    name = "hash"

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    def _tokens(self, text: str) -> list[str]:
        normalized = re.sub(r"\s+", " ", text.lower()).strip()
        words = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]", normalized)
        chinese = "".join(token for token in words if "\u4e00" <= token <= "\u9fff")
        bigrams = [chinese[i : i + 2] for i in range(max(0, len(chinese) - 1))]
        return words + bigrams

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in self._tokens(text):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class SentenceTransformerEmbeddingProvider:
    name = "sentence_transformers"

    def __init__(self, model_name: str, cache_dir: Path) -> None:
        self.model_name = model_name
        self.cache_dir = cache_dir
        self._model = None

    def _load_model(self):
        if self._model is None:
            huggingface_cache = self.cache_dir / "huggingface"
            huggingface_cache.mkdir(parents=True, exist_ok=True)
            os.environ.setdefault("HF_HOME", str(huggingface_cache))
            os.environ.setdefault("HF_HUB_CACHE", str(huggingface_cache / "hub"))
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(
                self.model_name,
                cache_folder=str(huggingface_cache),
                device="cpu",
            )
        return self._model

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        model = self._load_model()
        vectors = model.encode(
            list(texts),
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        model = self._load_model()
        vector = model.encode(text, normalize_embeddings=True, show_progress_bar=False)
        return vector.tolist()


def create_embedding_provider(
    provider: str, *, model_name: str, cache_dir: Path
) -> EmbeddingProvider:
    normalized = provider.strip().lower()
    if normalized == "hash":
        return HashEmbeddingProvider()
    if normalized == "sentence_transformers":
        return SentenceTransformerEmbeddingProvider(model_name, cache_dir)
    raise ValueError(f"未知 Embedding provider：{provider}")

