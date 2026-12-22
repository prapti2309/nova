"""Live two-service SEMANTIC RAG end-to-end verification (unmocked).

Uses offline-cached sentence-transformers/all-MiniLM-L6-v2 (384 dims) in the
main API (:8000) and the real PyTorch EXP01 inference service (:8001).
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[3]
INF_DIR = ROOT / "apps" / "inference"
API_DIR = ROOT / "apps" / "api"
INF_PY = INF_DIR / ".venv" / "Scripts" / "python.exe"
API_PY = API_DIR / ".venv" / "Scripts" / "python.exe"
CKPT = INF_DIR / "experiments" / "exp01" / "checkpoints" / "best.pt"
TOK = INF_DIR / "experiments" / "exp01" / "tok.model"


def wait_for(url: str, proc: subprocess.Popen, timeout: float = 45.0, check_fn=None) -> dict:
    deadline = time.monotonic() + timeout
    last_err = None
    with httpx.Client(trust_env=False, timeout=2.0) as hc:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"Process exited prematurely with code {proc.returncode} while waiting for {url}")
            try:
                r = hc.get(url)
                if r.status_code == 200:
                    data = r.json()
                    if check_fn is None or check_fn(data):
                        return data
                    last_err = f"check_fn rejected: {data}"
                else:
                    last_err = f"HTTP {r.status_code}"
            except Exception as exc:
                last_err = repr(exc)
            time.sleep(0.4)
    raise TimeoutError(f"Timed out waiting for {url} (last error: {last_err})")


def main() -> int:
    tmp_dir = Path(tempfile.mkdtemp(prefix="nova_sem_08c3_"))
    db_path = tmp_dir / "sem_live.db"
    inf_log = open(tmp_dir / "inference.log", "w", encoding="utf-8")
    api_log = open(tmp_dir / "api.log", "w", encoding="utf-8")

    inf_env = os.environ.copy()
    inf_env["NOVA_CHECKPOINT_PATH"] = str(CKPT)
    inf_env["NOVA_TOKENIZER_PATH"] = str(TOK)

    api_env = os.environ.copy()
    api_env["NOVA_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    api_env["NOVA_INFERENCE_SERVICE_URL"] = "http://127.0.0.1:8001"
    api_env["NOVA_UPLOAD_DIR"] = str(tmp_dir / "uploads")
    api_env["NOVA_SEMANTIC_INDEXING_ENABLED"] = "true"
    api_env["NOVA_EMBEDDING_MODEL"] = "sentence-transformers/all-MiniLM-L6-v2"
    api_env["HF_HUB_OFFLINE"] = "1"

    inf_proc = None
    api_proc = None
    try:
        inf_proc = subprocess.Popen(
            [str(INF_PY), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001"],
            cwd=str(INF_DIR), env=inf_env, stdout=inf_log, stderr=subprocess.STDOUT,
        )
        wait_for("http://127.0.0.1:8001/ready", inf_proc, check_fn=lambda d: d.get("model_loaded") is True)

        api_proc = subprocess.Popen(
            [str(API_PY), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=str(API_DIR), env=api_env, stdout=api_log, stderr=subprocess.STDOUT,
        )
        wait_for("http://127.0.0.1:8000/ready", api_proc)

        with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=90.0) as client:
            reg = client.post("/api/v1/auth/register", json={"full_name": "Sem Harness", "email": "sem08c3@nova.dev", "password": "Password123!"})
            assert reg.status_code == 201
            csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}

            up = client.post(
                "/api/v1/documents",
                files={"file": ("security.txt", b"Protecting user accounts with multi-factor authentication prevents unauthorized access.", "text/plain")},
                headers=csrf,
            )
            assert up.status_code == 201
            doc_id = up.json()["document"]["id"]

            # Allow up to 60s for first offline model load + embedding in background worker
            status = None
            for _ in range(150):
                status = client.get(f"/api/v1/documents/{doc_id}").json()["document"]["status"]
                if status in ("ready", "failed"):
                    break
                time.sleep(0.4)
            assert status == "ready", f"Document indexing failed or timed out: status={status}"

            cid = client.post("/api/v1/conversations", json={"title": "Semantic RAG", "document_scope": "manual"}, headers=csrf).json()["conversation"]["id"]
            assert client.post(f"/api/v1/conversations/{cid}/documents", json={"document_id": doc_id}, headers=csrf).status_code == 201

            t0 = time.monotonic()
            r = client.post(
                "/api/v1/chat/completions",
                json={"conversation_id": cid, "message": "How do I stop unauthorised people from entering my account?"},
                headers=csrf,
            )
            dt = round(time.monotonic() - t0, 4)
            assert r.status_code == 200
            assert "event: start" in r.text and "event: content" in r.text and "event: complete" in r.text
            assert '"rag_strategy": "semantic"' in r.text
            msgs = client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]
            assert msgs[-1]["role"] == "assistant"
            assert msgs[-1]["citations"][0]["filename"] == "security.txt"
            print("LIVE_SEMANTIC_CHAT: OK", {"latency_s": dt, "strategy": "semantic", "citations": msgs[-1]["citations"]})

            # Non-RAG control
            cid2 = client.post("/api/v1/conversations", json={"title": "Control", "document_scope": "manual"}, headers=csrf).json()["conversation"]["id"]
            r2 = client.post("/api/v1/chat/completions", json={"conversation_id": cid2, "message": "N.O.V.A. is an"}, headers=csrf)
            assert r2.status_code == 200 and "event: complete" in r2.text
            msgs2 = client.get(f"/api/v1/conversations/{cid2}/messages").json()["messages"]
            assert msgs2[-1]["citations"] == []
            print("NON_RAG_CONTROL: OK")

        print("LIVE_08C3_SEMANTIC_HARNESS: PASSED")
        return 0
    finally:
        for p in (api_proc, inf_proc):
            if p is not None and p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
        inf_log.close()
        api_log.close()


if __name__ == "__main__":
    sys.exit(main())
