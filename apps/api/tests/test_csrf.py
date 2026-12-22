import os
import tempfile
import pytest
from fastapi.testclient import TestClient

os.environ["NOVA_DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), 'nova_csrf_test.db')}"

from app.main import app  # noqa: E402
from app.core.database import Base, engine  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_csrf_enforcement():
    with TestClient(app) as client:
        # Unauthenticated mutation => 401
        assert client.post("/api/v1/conversations", json={"title": "Unauth"}).status_code == 401

        # Register session A
        ra = client.post("/api/v1/auth/register", json={"full_name": "User A", "email": "csrf_a@nova.dev", "password": "Password123!"})
        assert ra.status_code == 201
        csrf_a = ra.json()["csrf_token"]

        # Read-only GET works without CSRF header
        assert client.get("/api/v1/conversations").status_code == 200
        assert client.get("/api/v1/settings").status_code == 200

        # Missing CSRF token => 403
        assert client.post("/api/v1/conversations", json={"title": "No CSRF"}).status_code == 403
        assert client.patch("/api/v1/settings", json={"theme": "dark"}).status_code == 403

        # Wrong CSRF token => 403
        assert client.post("/api/v1/conversations", json={"title": "Bad"}, headers={"X-CSRF-Token": "wrong"}).status_code == 403

        # Valid CSRF token => 201 / 200
        assert client.post("/api/v1/conversations", json={"title": "Good"}, headers={"X-CSRF-Token": csrf_a}).status_code == 201
        assert client.patch("/api/v1/settings", json={"theme": "dark"}, headers={"X-CSRF-Token": csrf_a}).status_code == 200

        # Session B's CSRF token cannot be used in Session A
        client2 = TestClient(app)
        rb = client2.post("/api/v1/auth/register", json={"full_name": "User B", "email": "csrf_b@nova.dev", "password": "Password123!"})
        assert rb.status_code == 201
        csrf_b = rb.json()["csrf_token"]
        assert client.post("/api/v1/conversations", json={"title": "Cross"}, headers={"X-CSRF-Token": csrf_b}).status_code == 403
