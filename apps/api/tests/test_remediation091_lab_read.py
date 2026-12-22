import os
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def test_lab_read_apis_auth_security_and_real_data(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "admin_email", "labadmin091@nova.dev")

    with TestClient(app) as client:
        # 1. Unauthenticated => 401
        for path in (
            "/api/v1/lab/experiments",
            "/api/v1/lab/checkpoints",
            "/api/v1/lab/models",
            "/api/v1/lab/evaluations",
        ):
            assert client.get(path).status_code == 401

        # 2. Non-admin => 403
        r_user = client.post("/api/v1/auth/register", json={"full_name": "Norm User", "email": "norm091@nova.dev", "password": "Password123!"})
        assert r_user.status_code == 201
        assert client.get("/api/v1/lab/experiments").status_code == 403
        assert client.get("/api/v1/lab/evaluations").status_code == 403
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": r_user.json()["csrf_token"]})

        # 3. Admin => 200 with real EXP01 and 5 real evaluations
        r_admin = client.post("/api/v1/auth/register", json={"full_name": "Lab Admin", "email": "labadmin091@nova.dev", "password": "Password123!"})
        assert r_admin.status_code == 201

        exps = client.get("/api/v1/lab/experiments").json()["experiments"]
        assert any(e["experiment_id"] == "exp01" and e["experimental"] is True for e in exps)
        assert client.get("/api/v1/lab/experiments/exp01").status_code == 200
        assert client.get("/api/v1/lab/experiments/exp01/metrics").status_code == 200
        assert client.get("/api/v1/lab/experiments/missing_exp").status_code == 404

        ckpts = client.get("/api/v1/lab/checkpoints").json()["checkpoints"]
        assert any(c["experiment_id"] == "exp01" and c["filename"] == "best.pt" for c in ckpts)

        models = client.get("/api/v1/lab/models").json()
        assert models["architecture"]["name"] == "NovaTransformer"

        evals = client.get("/api/v1/lab/evaluations").json()["evaluations"]
        eval_ids = {e["evaluation_id"] for e in evals}
        for expected in ("rag_eval_08d", "rag_eval_08d2", "rag_eval_08e", "rag_eval_08e1", "rag_eval_08e2"):
            assert expected in eval_ids
            assert client.get(f"/api/v1/lab/evaluations/{expected}").status_code == 200

        # 4. Path traversal rejected
        assert client.get("/api/v1/lab/experiments/..%2F..%2Fetc").status_code in (400, 404)
        assert client.get("/api/v1/lab/evaluations/..%2Fsecret").status_code in (400, 404)
