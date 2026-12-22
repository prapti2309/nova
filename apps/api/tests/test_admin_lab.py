import os
import tempfile
import pytest
from fastapi.testclient import TestClient

os.environ["NOVA_DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), 'nova_admin_test.db')}"
os.environ["NOVA_ADMIN_EMAIL"] = "owner@example.com"

from app.core.config import get_settings  # noqa: E402
get_settings.cache_clear()

from app.main import app  # noqa: E402
from app.core.database import Base, engine  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_admin_only_lab_access():
    with TestClient(app) as client:
        # 1. Unauthenticated request => 401
        assert client.get("/api/v1/lab/status").status_code == 401

        # 2. Normal user (even if attempting to pass is_admin=True in payload) => 403
        r_user = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Regular User", "email": "user@example.com", "password": "Password123!", "is_admin": True},
        )
        assert r_user.status_code == 201
        assert r_user.json()["user"]["is_admin"] is False
        assert client.get("/api/v1/auth/session").json()["user"]["is_admin"] is False
        assert client.get("/api/v1/lab/status").status_code == 403

        # 3. Configured admin (case-insensitive normalization) => 200
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": r_user.json()["csrf_token"]})
        r_admin = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Admin User", "email": "Owner@Example.com", "password": "Password123!"},
        )
        assert r_admin.status_code == 201
        assert r_admin.json()["user"]["is_admin"] is True
        assert client.get("/api/v1/auth/session").json()["user"]["is_admin"] is True
        assert client.get("/api/v1/lab/status").status_code == 200
