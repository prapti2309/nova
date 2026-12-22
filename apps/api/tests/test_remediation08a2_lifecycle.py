from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.models.schema import ChunkEmbedding
from app.services.document_service import retrieve_semantic_chunks
from app.services.embedding_service import EmbeddingUnavailableError


class _FakeEmbedder:
    """Deterministic test double for upload-to-index lifecycle verification."""

    def __init__(self, fail: bool = False):
        self.model_name = "test-embed-v1"
        self.fail = fail

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.fail:
            raise EmbeddingUnavailableError("Simulated embedder down")
        return [[1.0, 0.0] for _ in texts]


def test_upload_to_vector_index_lifecycle(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "semantic_indexing_enabled", True)

    with TestClient(app) as client:
        reg = client.post("/api/v1/auth/register", json={"full_name": "Life User", "email": "life08a2@nova.dev", "password": "Password123!"})
        assert reg.status_code == 201
        uid = reg.json()["user"]["id"]
        csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}

        # 1. Embedding failure => document marked failed, no ChunkEmbedding rows persisted
        monkeypatch.setattr("app.api.routes.documents.get_embedder", lambda: _FakeEmbedder(fail=True))
        up_fail = client.post("/api/v1/documents", files={"file": ("life.txt", b"Semantic indexing lifecycle test", "text/plain")}, headers=csrf)
        assert up_fail.status_code == 201
        doc_id = up_fail.json()["document"]["id"]
        assert client.get(f"/api/v1/documents/{doc_id}").json()["document"]["status"] == "failed"

        # 2. Retry with working embedder => document ready, ChunkEmbedding persisted, retrievable
        monkeypatch.setattr("app.api.routes.documents.get_embedder", lambda: _FakeEmbedder(fail=False))
        retry = client.post(f"/api/v1/documents/{doc_id}/retry", headers=csrf)
        assert retry.status_code == 200
        assert client.get(f"/api/v1/documents/{doc_id}").json()["document"]["status"] == "ready"

        db = SessionLocal()
        try:
            assert db.query(ChunkEmbedding).filter(ChunkEmbedding.document_id == doc_id).count() == 1
            res = retrieve_semantic_chunks(db, uid, None, "library", [1.0, 0.0], expected_model_name="test-embed-v1")
            assert len(res) == 1 and res[0]["document_id"] == doc_id
        finally:
            db.close()
