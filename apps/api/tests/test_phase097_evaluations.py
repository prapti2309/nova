"""Phase 09.7 Model Evaluation Studio API & migration tests."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect

from app.main import app


def test_phase097_endpoints_require_admin_auth():
    client = TestClient(app)
    assert client.get("/api/v1/lab/registry/evaluations").status_code == 401
    assert client.get("/api/v1/lab/registry/evaluations/compare?a=1&b=2").status_code == 401
    assert client.post(
        "/api/v1/lab/registry/evaluations",
        json={"name": "Eval 1", "experiment_id": "exp01", "checkpoint_id": "fake"},
    ).status_code == 401


def test_alembic_0004_upgrade_and_downgrade():
    tmp = Path(tempfile.mkdtemp(prefix="nova_097_mig_"))
    db_file = tmp / "eval.db"
    env = os.environ.copy()
    env["NOVA_DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    alembic_exe = str(Path(sys.executable).parent / "alembic.exe")
    api_dir = Path(__file__).resolve().parents[1]

    r1 = subprocess.run([alembic_exe, "upgrade", "head"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r1.returncode == 0, r1.stderr
    eng = create_engine(env["NOVA_DATABASE_URL"], connect_args={"check_same_thread": False})
    assert "lab_evaluations" in set(inspect(eng).get_table_names())

    r2 = subprocess.run([alembic_exe, "downgrade", "0003_lab_experiments_checkpoints"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r2.returncode == 0, r2.stderr
    assert "lab_evaluations" not in set(inspect(eng).get_table_names())
