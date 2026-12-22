"""Repeatable two-service live RAG-to-PyTorch integration harness.

Starts the real inference service (:8001) and main FastAPI service (:8000)
using EXP01, polls readiness endpoints, executes an unmocked authenticated
RAG conversation + non-RAG control test over HTTP, and cleans up in finally.
"""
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


def wait_for(url: str, proc: subprocess.Popen, timeout: float = 30.0, check_fn=None) -> dict:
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
                    last_err = f"check_fn rejected payload: {data}"
                else:
                    last_err = f"HTTP {r.status_code}: {r.text[:200]}"
            except Exception as exc:
                last_err = repr(exc)
            time.sleep(0.4)
    raise TimeoutError(f"Timed out waiting for {url} (last error: {last_err})")


def main() -> int:
    if not CKPT.is_file() or not TOK.is_file():
        print("ERROR: EXP01 checkpoint or tokenizer missing.")
        return 1

    tmp_dir = Path(tempfile.mkdtemp(prefix="nova_live_08b3a_"))
    db_path = tmp_dir / "live_test.db"
    inf_log = open(tmp_dir / "inference.log", "w", encoding="utf-8")
    api_log = open(tmp_dir / "api.log", "w", encoding="utf-8")

    inf_env = os.environ.copy()
    inf_env["NOVA_CHECKPOINT_PATH"] = str(CKPT)
    inf_env["NOVA_TOKENIZER_PATH"] = str(TOK)

    api_env = os.environ.copy()
    api_env["NOVA_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    api_env["NOVA_INFERENCE_SERVICE_URL"] = "http://127.0.0.1:8001"
    api_env["NOVA_UPLOAD_DIR"] = str(tmp_dir / "uploads")

    inf_proc = None
    api_proc = None
    try:
        inf_proc = subprocess.Popen(
            [str(INF_PY), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001"],
            cwd=str(INF_DIR),
            env=inf_env,
            stdout=inf_log,
            stderr=subprocess.STDOUT,
        )
        wait_for("http://127.0.0.1:8001/health", inf_proc)
        inf_ready = wait_for(
            "http://127.0.0.1:8001/ready",
            inf_proc,
            check_fn=lambda d: d.get("model_loaded") is True,
        )
        print("inference_ready:", inf_ready)

        api_proc = subprocess.Popen(
            [str(API_PY), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=str(API_DIR),
            env=api_env,
            stdout=api_log,
            stderr=subprocess.STDOUT,
        )
        wait_for("http://127.0.0.1:8000/health", api_proc)
        api_ready = wait_for("http://127.0.0.1:8000/ready", api_proc)
        print("api_ready:", api_ready)

        with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=30.0) as client:
            reg = client.post(
                "/api/v1/auth/register",
                json={"full_name": "Live Harness", "email": "harness08b3a@nova.dev", "password": "Password123!"},
            )
            assert reg.status_code == 201, f"Register failed: {reg.status_code} {reg.text}"
            csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}

            up = client.post(
                "/api/v1/documents",
                files={"file": ("live_rag.txt", b"RMSNorm normalizes activations cleanly in N.O.V.A.", "text/plain")},
                headers=csrf,
            )
            assert up.status_code == 201, f"Upload failed: {up.status_code} {up.text}"
            doc_id = up.json()["document"]["id"]

            # Poll document until ready
            for _ in range(25):
                status = client.get(f"/api/v1/documents/{doc_id}").json()["document"]["status"]
                if status == "ready":
                    break
                time.sleep(0.2)
            assert status == "ready", f"Document did not reach ready state: {status}"

            cid = client.post(
                "/api/v1/conversations",
                json={"title": "Live RAG", "document_scope": "manual"},
                headers=csrf,
            ).json()["conversation"]["id"]
            assert client.post(f"/api/v1/conversations/{cid}/documents", json={"document_id": doc_id}, headers=csrf).status_code == 201

            t0 = time.monotonic()
            r_rag = client.post(
                "/api/v1/chat/completions",
                json={"conversation_id": cid, "message": "What does RMSNorm do?"},
                headers=csrf,
            )
            dt_rag = round(time.monotonic() - t0, 4)
            assert r_rag.status_code == 200
            assert "event: start" in r_rag.text and "event: content" in r_rag.text and "event: complete" in r_rag.text
            assert '"rag_strategy": "keyword"' in r_rag.text
            msgs_rag = client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]
            assert msgs_rag[-1]["role"] == "assistant"
            assert msgs_rag[-1]["citations"][0]["filename"] == "live_rag.txt"
            print("rag_chat: OK", {"latency_s": dt_rag, "strategy": "keyword", "citations": msgs_rag[-1]["citations"]})

            # Non-RAG control test
            cid2 = client.post(
                "/api/v1/conversations",
                json={"title": "Non-RAG Control", "document_scope": "manual"},
                headers=csrf,
            ).json()["conversation"]["id"]
            t1 = time.monotonic()
            r_ctl = client.post(
                "/api/v1/chat/completions",
                json={"conversation_id": cid2, "message": "N.O.V.A. is an"},
                headers=csrf,
            )
            dt_ctl = round(time.monotonic() - t1, 4)
            assert r_ctl.status_code == 200 and "event: complete" in r_ctl.text
            msgs_ctl = client.get(f"/api/v1/conversations/{cid2}/messages").json()["messages"]
            assert msgs_ctl[-1]["role"] == "assistant" and msgs_ctl[-1]["citations"] == []
            print("non_rag_control: OK", {"latency_s": dt_ctl, "citations": []})

        print("LIVE_08B3A_HARNESS: PASSED")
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
