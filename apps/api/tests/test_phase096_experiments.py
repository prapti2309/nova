"""Phase 09.6 Experiment, Checkpoint & Model Version Management tests."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_phase096_endpoints_require_admin_auth():
    client = TestClient(app)
    assert client.get("/api/v1/lab/registry/experiments").status_code == 401
    assert client.post("/api/v1/lab/registry/experiments", json={"id": "exp_t", "name": "Test"}).status_code == 401
    assert client.get("/api/v1/lab/registry/experiments/compare?a=exp01&b=exp02").status_code == 401
    assert client.get("/api/v1/lab/registry/checkpoints").status_code == 401
    assert client.get("/api/v1/lab/registry/model-versions").status_code == 401


def test_alembic_0003_migration_file_exists_and_exp01_preserved():
    api_root = Path(__file__).resolve().parents[1]
    mig = api_root / "alembic" / "versions" / "0003_lab_experiments_checkpoints.py"
    assert mig.is_file()
    exp01_best = api_root.parent / "inference" / "experiments" / "exp01" / "checkpoints" / "best.pt"
    assert exp01_best.is_file()
