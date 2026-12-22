import math
import pytest

from app.core.database import Base, SessionLocal, engine
from app.models.schema import ChunkEmbedding, Conversation, ConversationDocument, Document, DocumentChunk, User
from app.services.document_service import retrieve_semantic_chunks
from app.services.embedding_service import (
    EmbeddingUnavailableError,
    SentenceTransformerEmbedder,
    cosine_similarity,
    normalize_vector,
    pack_vector,
    unpack_vector,
)


def test_vector_math_and_packing():
    v = normalize_vector([3.0, 4.0])
    assert math.isclose(v[0], 0.6, rel_tol=1e-6)
    assert math.isclose(v[1], 0.8, rel_tol=1e-6)

    blob = pack_vector(v)
    restored = unpack_vector(blob, 2)
    assert math.isclose(cosine_similarity(v, restored), 1.0, rel_tol=1e-6)

    with pytest.raises(ValueError, match="dimension mismatch"):
        cosine_similarity([1.0, 0.0], [1.0, 0.0, 0.0])

    with pytest.raises(ValueError, match="byte length"):
        unpack_vector(blob, 3)

    with pytest.raises(ValueError, match="non-finite"):
        normalize_vector([float("nan"), 1.0])


def test_embedder_fails_honestly_when_unavailable():
    embedder = SentenceTransformerEmbedder(model_name="nova/nonexistent-model-for-test-only")
    with pytest.raises(EmbeddingUnavailableError):
        embedder.embed_texts(["hello"])


def test_semantic_retrieval_isolation_and_scope():
    """Uses deterministic synthetic vectors (not a real embedding model)."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        u1 = User(full_name="Sem A", email="sema@nova.dev", password_hash="x")
        u2 = User(full_name="Sem B", email="semb@nova.dev", password_hash="x")
        db.add_all([u1, u2])
        db.flush()

        c1 = Conversation(user_id=u1.id, title="Manual Chat", document_scope="manual")
        d1 = Document(user_id=u1.id, object_key=f"{u1.id}/d1.txt", filename="d1.txt", detected_format="txt", size_bytes=10, status="ready")
        d2 = Document(user_id=u1.id, object_key=f"{u1.id}/d2.txt", filename="d2.txt", detected_format="txt", size_bytes=10, status="failed")
        d3 = Document(user_id=u2.id, object_key=f"{u2.id}/d3.txt", filename="d3.txt", detected_format="txt", size_bytes=10, status="ready")
        db.add_all([c1, d1, d2, d3])
        db.flush()

        ch1 = DocumentChunk(document_id=d1.id, chunk_index=1, page_number=1, text="relevant attention doc")
        ch2 = DocumentChunk(document_id=d2.id, chunk_index=1, page_number=1, text="failed doc should not appear")
        ch3 = DocumentChunk(document_id=d3.id, chunk_index=1, page_number=1, text="user b private doc")
        db.add_all([ch1, ch2, ch3])
        db.flush()

        db.add_all([
            ChunkEmbedding(document_chunk_id=ch1.id, document_id=d1.id, model_name="test-vec", dimension=2, vector_blob=pack_vector([1.0, 0.0])),
            ChunkEmbedding(document_chunk_id=ch2.id, document_id=d2.id, model_name="test-vec", dimension=2, vector_blob=pack_vector([1.0, 0.0])),
            ChunkEmbedding(document_chunk_id=ch3.id, document_id=d3.id, model_name="test-vec", dimension=2, vector_blob=pack_vector([1.0, 0.0])),
        ])
        db.commit()

        # Manual scope before attachment => empty
        assert retrieve_semantic_chunks(db, u1.id, c1.id, "manual", [1.0, 0.0]) == []

        # Attach d1 => returns d1 only (d2 failed, d3 belongs to u2)
        db.add(ConversationDocument(conversation_id=c1.id, document_id=d1.id))
        db.commit()
        res = retrieve_semantic_chunks(db, u1.id, c1.id, "manual", [1.0, 0.0])
        assert len(res) == 1 and res[0]["filename"] == "d1.txt" and res[0]["score"] == 1.0

        # Library scope for u1 still excludes d2 (failed) and d3 (u2)
        lib = retrieve_semantic_chunks(db, u1.id, c1.id, "library", [1.0, 0.0])
        assert len(lib) == 1 and lib[0]["filename"] == "d1.txt"
    finally:
        db.close()
