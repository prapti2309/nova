"""Remediation 09.10: End-to-end LAB workflow verification against real FastAPI routes."""
import tempfile
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import rate_limiter
from app.main import app


def test_lab_e2e_workflow_models_datasets_experiments_preflight_jobs(monkeypatch):
    rate_limiter.reset()
    uid = uuid.uuid4().hex[:8]
    email = f"e2e0910-{uid}@nova.dev"
    tmp_store = Path(tempfile.mkdtemp(prefix="nova_0910_ds_"))
    s = get_settings()
    monkeypatch.setattr(s, "admin_email", email)
    monkeypatch.setattr(s, "lab_dataset_dir", str(tmp_store))

    with TestClient(app) as client:
        # 1. Unauthenticated access rejected
        assert client.get("/api/v1/lab/registry/models").status_code == 401
        assert client.get("/api/v1/lab/training/jobs").status_code == 401

        # 2. Authenticate as designated admin
        ra = client.post(
            "/api/v1/auth/register",
            json={"full_name": "E2E Admin", "email": email, "password": "Password123!"},
        )
        assert ra.status_code in (200, 201), ra.text
        csrf = {"X-CSRF-Token": ra.json()["csrf_token"]}

        # 3. Missing CSRF rejected on mutation
        assert client.post("/api/v1/lab/registry/experiments", json={"id": f"nocsrf_{uid}", "name": "No CSRF"}).status_code == 403

        # 4. Register model
        rm = client.post(
            "/api/v1/lab/registry/models",
            json={"name": f"nova-tiny-{uid}", "version": "0.1.0", "architecture": "NovaTransformer", "config": {"dim": 64}},
            headers=csrf,
        )
        assert rm.status_code == 201, rm.text
        model_id = rm.json()["model"]["id"]

        # 5. Register real dataset & verify private storage + duplicate detection
        content = f"NOVA end to end dataset corpus {uid}.\n" * 5
        rd = client.post(
            "/api/v1/lab/registry/datasets",
            json={"name": f"ds-{uid}", "version": "1", "format": "txt", "source": "local", "licence": "CC0", "content": content},
            headers=csrf,
        )
        assert rd.status_code == 201, rd.text
        dataset_id = rd.json()["dataset"]["id"]
        assert len(list(tmp_store.glob("*.txt"))) == 1

        rdup = client.post(
            "/api/v1/lab/registry/datasets",
            json={"name": f"ds-dup-{uid}", "version": "1", "format": "txt", "source": "local", "licence": "CC0", "content": content},
            headers=csrf,
        )
        assert rdup.status_code == 409

        # 6. Create experiment (EXP01 remains immutable)
        assert client.post("/api/v1/lab/registry/experiments", json={"id": "exp01", "name": "Blocked"}, headers=csrf).status_code == 409
        exp_id = f"exp0910_{uid}"
        rexp = client.post("/api/v1/lab/registry/experiments", json={"id": exp_id, "name": "E2E Exp"}, headers=csrf)
        assert rexp.status_code == 201, rexp.text

        # 7. Hardware resource preflight: CPU allowed, explicit CUDA rejected on CPU-only host
        rpf_cpu = client.post(
            "/api/v1/lab/hardware/preflight",
            json={"param_count": 114752, "batch_size": 2, "context_length": 64, "requested_device": "cpu"},
            headers=csrf,
        )
        assert rpf_cpu.status_code == 200
        assert rpf_cpu.json()["safe_to_start"] is True

        rpf_cuda = client.post(
            "/api/v1/lab/hardware/preflight",
            json={"param_count": 114752, "batch_size": 2, "context_length": 64, "requested_device": "cuda", "allow_fallback": False},
            headers=csrf,
        )
        assert rpf_cuda.status_code == 200
        assert rpf_cuda.json()["safe_to_start"] is False

        # 8. Create training job -> verify queued (not falsely running) -> cancel
        rj = client.post(
            "/api/v1/lab/training/jobs",
            json={"model_id": model_id, "dataset_id": dataset_id, "experiment_id": exp_id, "total_steps": 4},
            headers=csrf,
        )
        assert rj.status_code == 201, rj.text
        job_id = rj.json()["job"]["id"]
        assert rj.json()["job"]["status"] == "queued"

        rc = client.post(f"/api/v1/lab/training/jobs/{job_id}/cancel", headers=csrf)
        assert rc.status_code == 200, rc.text
        assert rc.json()["job"]["status"] in ("cancelled", "cancelling") or rc.json()["job"]["cancel_requested"] is True
