"""Remediation 09.6.1 integration tests: Migration 0003, Experiment CRUD, Checkpoint & Model Version lifecycle."""
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect

from app.core.config import get_settings
from app.core.security import rate_limiter
from app.main import app


def test_alembic_0003_fresh_upgrade_idempotent_and_downgrade():
    tmp = Path(tempfile.mkdtemp(prefix="nova_0961_mig_"))
    db_file = tmp / "fresh.db"
    env = os.environ.copy()
    env["NOVA_DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    alembic_exe = str(Path(sys.executable).parent / "alembic.exe")
    api_dir = Path(__file__).resolve().parents[1]

    r1 = subprocess.run([alembic_exe, "upgrade", "head"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r1.returncode == 0, r1.stderr

    eng = create_engine(env["NOVA_DATABASE_URL"], connect_args={"check_same_thread": False})
    tables = set(inspect(eng).get_table_names())
    assert {"lab_experiments", "lab_checkpoints", "lab_model_versions"}.issubset(tables)

    # Idempotent repeat upgrade
    r2 = subprocess.run([alembic_exe, "upgrade", "head"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r2.returncode == 0, r2.stderr

    # Downgrade one step cleanly in disposable DB
    r3 = subprocess.run([alembic_exe, "downgrade", "0002_lab_training_jobs"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r3.returncode == 0, r3.stderr
    tables_after = set(inspect(eng).get_table_names())
    assert "lab_experiments" not in tables_after
    assert "lab_checkpoints" not in tables_after
    assert "lab_model_versions" not in tables_after


def test_experiment_crud_compare_and_exp01_protection(monkeypatch):
    rate_limiter.reset()
    uid = uuid.uuid4().hex[:8]
    email = f"exp0961-{uid}@nova.dev"
    s = get_settings()
    monkeypatch.setattr(s, "admin_email", email)

    with TestClient(app) as client:
        ra = client.post("/api/v1/auth/register", json={"full_name": "Exp Admin", "email": email, "password": "Password123!"})
        assert ra.status_code in (200, 201), ra.text
        csrf = {"X-CSRF-Token": ra.json()["csrf_token"]}

        # EXP01 is reserved and immutable
        r_exp01 = client.post("/api/v1/lab/registry/experiments", json={"id": "exp01", "name": "Bad"}, headers=csrf)
        assert r_exp01.status_code == 409

        id_a = f"exp_a_{uid}"
        id_b = f"exp_b_{uid}"
        ra_exp = client.post(
            "/api/v1/lab/registry/experiments",
            json={"id": id_a, "name": "Exp A", "tokenizer_sha256": "a" * 64},
            headers=csrf,
        )
        assert ra_exp.status_code == 201, ra_exp.text
        rb_exp = client.post(
            "/api/v1/lab/registry/experiments",
            json={"id": id_b, "name": "Exp B", "tokenizer_sha256": "b" * 64},
            headers=csrf,
        )
        assert rb_exp.status_code == 201, rb_exp.text

        # Honest comparability check: different tokenizers => not directly comparable
        rcmp = client.get(f"/api/v1/lab/registry/experiments/compare?a={id_a}&b={id_b}")
        assert rcmp.status_code == 200
        assert rcmp.json()["directly_comparable"] is False

        # Update & archive
        ru = client.patch(f"/api/v1/lab/registry/experiments/{id_a}", json={"name": "Exp A v2"}, headers=csrf)
        assert ru.status_code == 200
        assert ru.json()["experiment"]["name"] == "Exp A v2"

        rarch = client.post(f"/api/v1/lab/registry/experiments/{id_a}/archive", headers=csrf)
        assert rarch.status_code == 200
        assert rarch.json()["experiment"]["status"] == "archived"
