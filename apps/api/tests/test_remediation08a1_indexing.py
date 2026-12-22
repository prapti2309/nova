import pytest

from app.core.database import Base, SessionLocal, engine
from app.models.schema import ChunkEmbedding, Document, DocumentChunk, User
from app.services.document_service import index_document_embeddings, retrieve_semantic_chunks
from app.services.embedding_service import EmbeddingUnavailableError


class _DeterministicTestEmbedder:
    """Test double only — NOT a real sentence-transformer model."""

    def __init__(self, model_name: str = "test-model-v1", fail: bool = False):
        self.model_name = model_name
        self.fail = fail

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.fail:
            raise EmbeddingUnavailableError("Simulated embedder failure")
        return [[1.0, float(i + 1)] for i in range(len(texts))]


def test_indexing_idempotency_failure_safety_and_model_mismatch():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        u = User(full_name="Idx User", email="idx08a1@nova.dev", password_hash="x")
        db.add(u)
        db.flush()
        d = Document(user_id=u.id, object_key=f"{u.id}/idx.txt", filename="idx.txt", detected_format="txt", size_bytes=20, status="ready")
        db.add(d)
        db.flush()
        c1 = DocumentChunk(document_id=d.id, chunk_index=1, page_number=1, text="chunk one")
        c2 = DocumentChunk(document_id=d.id, chunk_index=2, page_number=1, text="chunk two")
        db.add_all([c1, c2])
        db.commit()

        # First index succeeds
        e1 = _DeterministicTestEmbedder("model-v1")
        assert index_document_embeddings(db, d, [c1, c2], e1) == 2
        db.commit()
        assert db.query(ChunkEmbedding).filter(ChunkEmbedding.document_id == d.id).count() == 2

        # Reindex with same model is idempotent (still 2 rows)
        assert index_document_embeddings(db, d, [c1, c2], e1) == 2
        db.commit()
        assert db.query(ChunkEmbedding).filter(ChunkEmbedding.document_id == d.id).count() == 2

        # Failed reindex does NOT destroy existing valid index
        with pytest.raises(EmbeddingUnavailableError):
            index_document_embeddings(db, d, [c1, c2], _DeterministicTestEmbedder("model-v2", fail=True))
        assert db.query(ChunkEmbedding).filter(ChunkEmbedding.document_id == d.id).count() == 2

        # Model mismatch rejected during semantic retrieval
        with pytest.raises(ValueError, match="model mismatch"):
            retrieve_semantic_chunks(db, u.id, None, "library", [1.0, 1.0], expected_model_name="model-v2")

        # Matching model succeeds
        res = retrieve_semantic_chunks(db, u.id, None, "library", [1.0, 1.0], expected_model_name="model-v1")
        assert len(res) == 2
    finally:
        db.close()
