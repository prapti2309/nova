from contextlib import contextmanager
import httpx
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


class _FakeStreamResp:
    def __init__(self, status_code: int, chunks: list[str] | None = None):
        self.status_code = status_code
        self._chunks = chunks or []

    def iter_text(self):
        for c in self._chunks:
            yield c


def test_inference_integration_contract(monkeypatch):
    s = get_settings()
    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Inf User", "email": "inf07a@nova.dev", "password": "Password123!"},
        )
        assert reg.status_code == 201
        csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}
        cid = client.post("/api/v1/conversations", json={"title": "Inf Test"}, headers=csrf).json()["conversation"]["id"]

        # 1. Service unconfigured => inference_unavailable, no assistant message saved
        monkeypatch.setattr(s, "inference_service_url", "")
        r1 = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "Hi"}, headers=csrf)
        assert "event: error" in r1.text and "inference_unavailable" in r1.text
        assert len(client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]) == 1

        # 2. Mocked HTTP 503 (model not loaded) => inference_error, no assistant message saved
        monkeypatch.setattr(s, "inference_service_url", "http://127.0.0.1:8001")

        @contextmanager
        def fake_503(*args, **kwargs):
            yield _FakeStreamResp(503)

        monkeypatch.setattr(httpx.Client, "stream", fake_503)
        r2 = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "Test 503"}, headers=csrf)
        assert "event: error" in r2.text and "inference_error" in r2.text
        assert len(client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]) == 2

        # 3. Mocked timeout => inference_unreachable
        @contextmanager
        def fake_timeout(*args, **kwargs):
            raise httpx.TimeoutException("timed out")
            yield  # pragma: no cover

        monkeypatch.setattr(httpx.Client, "stream", fake_timeout)
        r3 = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "Test timeout"}, headers=csrf)
        assert "event: error" in r3.text and "inference_unreachable" in r3.text

        # 4. Mocked streaming success => start + content + complete, assistant message persisted once
        @contextmanager
        def fake_ok(*args, **kwargs):
            yield _FakeStreamResp(200, ["Hello ", "from ", "N.O.V.A."])

        monkeypatch.setattr(httpx.Client, "stream", fake_ok)
        r4 = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "Say hi"}, headers=csrf)
        assert "event: start" in r4.text
        assert "event: content" in r4.text
        assert "event: complete" in r4.text
        msgs = client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]
        assert msgs[-1]["role"] == "assistant"
        assert msgs[-1]["content"] == "Hello from N.O.V.A."
