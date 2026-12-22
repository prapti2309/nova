import os
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import Base
from app.core.security import rate_limiter
from app.main import app
from app.models.schema import LabDataset, LabModel


def test_alembic_existing_db_adoption_preserves_records():
    tmp = Path(tempfile.mkdtemp(prefix="nova_adopt_"))
    db_file = tmp / "existing.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    # Build pre-Alembic DB with existing records
    eng = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    db = sessionmaker(bind=eng)()
    db.add(LabModel(name="existing-m", version="0.1", architecture="NovaTransformer"))
    db.add(LabDataset(name="existing-d", version="1", format="txt", source="local", licence="CC0", sha256="a" * 64, size_bytes=12, record_count=1))
    db.commit()
    db.close()

    env = os.environ.copy()
    env["NOVA_DATABASE_URL"] = db_url
    alembic_exe = str(Path(sys.executable).parent / "alembic.exe")
    api_dir = Path(__file__).resolve().parents[1]

    r_stamp = subprocess.run([alembic_exe, "stamp", "head"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r_stamp.returncode == 0, r_stamp.stderr
    r_up = subprocess.run([alembic_exe, "upgrade", "head"], cwd=str(api_dir), env=env, capture_output=True, text=True)
    assert r_up.returncode == 0, r_up.stderr

    db2 = sessionmaker(bind=eng)()
    assert db2.query(LabModel).filter(LabModel.name == "existing-m").count() == 1
    assert db2.query(LabDataset).filter(LabDataset.name == "existing-d").count() == 1
    db2.close()


def test_dataset_byte_limit_413_and_deactivation_preserves_file(monkeypatch):
    import uuid
    rate_limiter.reset()
    tmp_store = Path(tempfile.mkdtemp(prefix="nova_ds_store_"))
    email = f"int0933b-{uuid.uuid4().hex[:8]}@nova.dev"
    s = get_settings()
    monkeypatch.setattr(s, "admin_email", email)
    monkeypatch.setattr(s, "lab_dataset_dir", str(tmp_store))

    with TestClient(app) as client:
        ra = client.post("/api/v1/auth/register", json={"full_name": "Int Admin", "email": email, "password": "Password123!"})
        assert ra.status_code in (200, 201), ra.text
        csrf = {"X-CSRF-Token": ra.json()["csrf_token"]}

        # Multibyte UTF-8: 1.5M chars * 4 bytes = 6 MB > 5 MB byte limit => HTTP 413
        big_utf8 = "😀" * 1_500_000
        r_big = client.post(
            "/api/v1/lab/registry/datasets",
            json={"name": "big", "version": "1", "format": "txt", "source": "local", "licence": "CC0", "content": big_utf8},
            headers=csrf,
        )
        assert r_big.status_code == 413

        # Valid dataset saved on disk; deactivation preserves file
        r_ok = client.post(
            "/api/v1/lab/registry/datasets",
            json={"name": "keepfile", "version": "1", "format": "txt", "source": "local", "licence": "CC0", "content": f"preserve me {uuid.uuid4().hex}"},
            headers=csrf,
        )
        assert r_ok.status_code == 201
        did = r_ok.json()["dataset"]["id"]
        files_before = list(tmp_store.glob("*.txt"))
        assert len(files_before) == 1

        assert client.delete(f"/api/v1/lab/registry/datasets/{did}", headers=csrf).status_code == 200
        assert files_before[0].is_file()
