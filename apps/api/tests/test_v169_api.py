import os
import tempfile
import pytest
from fastapi.testclient import TestClient

os.environ["NOVA_DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), 'nova_v169_test.db')}"
os.environ["NOVA_INFERENCE_SERVICE_URL"] = ""

from app.main import app  # noqa: E402
from app.core.database import Base, engine  # noqa: E402


from app.core.security import rate_limiter  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    rate_limiter.reset()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_v169_health_auth_isolation_and_honest_sse():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").json()["inference_configured"] is False

        r1 = client.post("/api/v1/auth/register", json={"full_name": "Alice", "email": "alice@nova.dev", "password": "Password123!"})
        assert r1.status_code == 201
        csrf_a = r1.json()["csrf_token"]
        h_a = {"X-CSRF-Token": csrf_a}
        assert client.get("/api/v1/auth/session").status_code == 200

        c_res = client.post("/api/v1/conversations", json={"title": "Alice chat"}, headers=h_a)
        assert c_res.status_code == 201
        cid = c_res.json()["conversation"]["id"]

        # Honest unavailable inference event (no fabricated reply)
        stream = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "Hello"}, headers=h_a)
        assert stream.status_code == 200
        assert "event: start" in stream.text
        assert "event: error" in stream.text
        assert "inference_unavailable" in stream.text

        # Second user cannot access Alice's conversation
        client.post("/api/v1/auth/logout", headers=h_a)
        r2 = client.post("/api/v1/auth/register", json={"full_name": "Bob", "email": "bob@nova.dev", "password": "Password123!"})
        assert r2.status_code == 201
        h_b = {"X-CSRF-Token": r2.json()["csrf_token"]}
        assert client.get(f"/api/v1/conversations/{cid}").status_code == 404
        assert client.delete(f"/api/v1/conversations/{cid}", headers=h_b).status_code == 404
