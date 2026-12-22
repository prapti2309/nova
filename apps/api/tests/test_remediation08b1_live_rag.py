from contextlib import contextmanager
import httpx
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def test_rag_context_reaches_inference_and_persists_citations(monkeypatch):
    s = get_settings()
    captured_payloads = []

    class _FakeResp:
        status_code = 200

        def iter_text(self):
            yield "Grounded reply"

    @contextmanager
    def fake_stream(*args, **kwargs):
        captured_payloads.append(kwargs.get("json"))
        yield _FakeResp()

    monkeypatch.setattr(s, "inference_service_url", "http://127.0.0.1:8001")
    monkeypatch.setattr(httpx.Client, "stream", fake_stream)

    with TestClient(app) as client:
        reg = client.post("/api/v1/auth/register", json={"full_name": "RagChat", "email": "ragchat08b1@nova.dev", "password": "Password123!"})
        csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}

        up = client.post("/api/v1/documents", files={"file": ("policy.txt", b"Refund window is thirty days.", "text/plain")}, headers=csrf)
        doc_id = up.json()["document"]["id"]
        cid = client.post("/api/v1/conversations", json={"title": "Policy", "document_scope": "manual"}, headers=csrf).json()["conversation"]["id"]
        client.post(f"/api/v1/conversations/{cid}/documents", json={"document_id": doc_id}, headers=csrf)

        r = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "What is the refund window?"}, headers=csrf)
        assert r.status_code == 200
        assert "event: complete" in r.text
        assert len(captured_payloads) == 1
        assert "<retrieved_document" in (captured_payloads[0].get("context") or "")
        assert "policy.txt" in (captured_payloads[0].get("context") or "")

        msgs = client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]
        assert msgs[-1]["role"] == "assistant"
        assert msgs[-1]["citations"][0]["filename"] == "policy.txt"
