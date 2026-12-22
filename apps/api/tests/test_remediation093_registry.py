from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import Base, engine
from app.core.security import rate_limiter
from app.main import app


def test_lab_model_and_dataset_registry(monkeypatch):
    rate_limiter.reset()
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(get_settings(), "admin_email", "regadmin@nova.dev")

    with TestClient(app) as client:
        # Unauth => 401
        assert client.get("/api/v1/lab/registry/models").status_code == 401

        # Non-admin => 403
        ru = client.post("/api/v1/auth/register", json={"full_name": "Reg User", "email": "reguser@nova.dev", "password": "Password123!"})
        assert client.get("/api/v1/lab/registry/models").status_code == 403
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": ru.json()["csrf_token"]})

        # Admin register & CSRF check
        ra = client.post("/api/v1/auth/register", json={"full_name": "Reg Admin", "email": "regadmin@nova.dev", "password": "Password123!"})
        csrf = {"X-CSRF-Token": ra.json()["csrf_token"]}
        assert client.post("/api/v1/lab/registry/models", json={"name": "nova-1", "version": "0.1"}).status_code == 403

        # Register model + duplicate rejected
        m1 = client.post("/api/v1/lab/registry/models", json={"name": "nova-1", "version": "0.1", "param_count": 114752}, headers=csrf)
        assert m1.status_code == 201
        mid = m1.json()["model"]["id"]
        assert client.post("/api/v1/lab/registry/models", json={"name": "nova-1", "version": "0.1"}, headers=csrf).status_code == 409
        assert client.patch(f"/api/v1/lab/registry/models/{mid}", json={"status": "inactive"}, headers=csrf).json()["model"]["status"] == "inactive"

        # Malformed JSONL rejected
        bad = client.post("/api/v1/lab/registry/datasets", json={"name": "bad", "version": "1", "format": "jsonl", "source": "local", "licence": "CC0", "content": "not json"}, headers=csrf)
        assert bad.status_code == 400

        # Valid JSONL registered + duplicate checksum rejected + deactivation
        ds_body = {"name": "demo", "version": "1", "format": "jsonl", "source": "local", "licence": "CC0", "content": '{"text":"hello nova"}\n{"text":"second line"}'}
        d1 = client.post("/api/v1/lab/registry/datasets", json=ds_body, headers=csrf)
        assert d1.status_code == 201
        did = d1.json()["dataset"]["id"]
        assert d1.json()["dataset"]["record_count"] == 2
        assert client.post("/api/v1/lab/registry/datasets", json=ds_body, headers=csrf).status_code == 409
        assert client.delete(f"/api/v1/lab/registry/datasets/{did}", headers=csrf).json()["status"] == "inactive"
