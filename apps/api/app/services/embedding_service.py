"""Dedicated embedding service and SQLite float32 vector utilities.

Never returns random or fabricated embeddings when sentence-transformers is unavailable.
"""
import math
import struct
from app.core.config import get_settings


class EmbeddingUnavailableError(Exception):
    pass


def normalize_vector(vec: list[float]) -> list[float]:
    if not vec:
        raise ValueError("Embedding vector must not be empty.")
    if not all(math.isfinite(x) for x in vec):
        raise ValueError("Embedding vector contains non-finite values.")
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0.0:
        raise ValueError("Embedding vector has zero norm.")
    return [x / norm for x in vec]


def pack_vector(vec: list[float]) -> bytes:
    return struct.pack(f"<{len(vec)}f", *vec)


def unpack_vector(blob: bytes, expected_dim: int) -> list[float]:
    if len(blob) != expected_dim * 4:
        raise ValueError("Stored vector byte length does not match expected dimension.")
    return list(struct.unpack(f"<{expected_dim}f", blob))


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError(f"Vector dimension mismatch: {len(a)} != {len(b)}")
    if not a:
        raise ValueError("Vectors must not be empty.")
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


class SentenceTransformerEmbedder:
    """Lazy-loaded sentence-transformers wrapper (single instance per process)."""

    def __init__(self, model_name: str | None = None, device: str | None = None):
        s = get_settings()
        self.model_name = model_name or s.embedding_model
        self.device = device or s.embedding_device
        self._model = None

    def _load(self):
        if self._model is not None:
            return self._model
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbeddingUnavailableError(
                "sentence-transformers is not installed. Semantic embeddings are unavailable."
            ) from exc
        try:
            self._model = SentenceTransformer(self.model_name, device=self.device)
        except Exception as exc:
            raise EmbeddingUnavailableError(
                f"Failed to load embedding model '{self.model_name}'."
            ) from exc
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load()
        bs = get_settings().embedding_batch_size
        vectors = model.encode(texts, batch_size=bs, normalize_embeddings=True)
        return [normalize_vector([float(v) for v in row]) for row in vectors]


_embedder_instance: SentenceTransformerEmbedder | None = None


def get_embedder() -> SentenceTransformerEmbedder:
    """Return process-wide singleton embedder instance (lazy-loaded)."""
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = SentenceTransformerEmbedder()
    return _embedder_instance
