from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import Base, engine
from app.core.security import rate_limiter
from app.main import app


def test_training_job_lifecycle_guards(monkeypatch):
    rate_limiter.reset()
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(get_settings(), "admin_email", "tjadmin@nova.dev")

    with TestClient(app) as client:
        assert client.get("/api/v1/lab/training/jobs").status_code == 401
        ra = client.post("/api/v1/auth/register", json={"full_name": "TJ Admin", "email": "tjadmin@nova.dev", "password": "Password123!"})
        csrf = {"X-CSRF-Token": ra.json()["csrf_token"]}

        mid = client.post("/api/v1/lab/registry/models", json={"name": "tj-m", "version": "1"}, headers=csrf).json()["model"]["id"]
        did = client.post(
            "/api/v1/lab/registry/datasets",
            json={"name": "tj-d", "version": "1", "format": "txt", "source": "local", "licence": "CC0", "content": "sample training text"},
            headers=csrf,
        ).json()["dataset"]["id"]

        # Immutable EXP01 blocked
        assert client.post("/api/v1/lab/training/jobs", json={"model_id": mid, "dataset_id": did, "experiment_id": "exp01"}, headers=csrf).status_code == 409

        # Queue job + duplicate active blocked
        j1 = client.post("/api/v1/lab/training/jobs", json={"model_id": mid, "dataset_id": did, "experiment_id": "exp02", "total_steps": 20}, headers=csrf)
        assert j1.status_code == 201
        jid = j1.json()["job"]["id"]
        assert client.post("/api/v1/lab/training/jobs", json={"model_id": mid, "dataset_id": did, "experiment_id": "exp02"}, headers=csrf).status_code == 409

        # Cancel queued job -> cancelled; cancelling again -> 409
        c1 = client.post(f"/api/v1/lab/training/jobs/{jid}/cancel", headers=csrf)
        assert c1.status_code == 200 and c1.json()["job"]["status"] == "cancelled"
        assert client.post(f"/api/v1/lab/training/jobs/{jid}/cancel", headers=csrf).status_code == 409
