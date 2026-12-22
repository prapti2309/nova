# N.O.V.A. — Remediation 09.7 Report
## Model Evaluation Studio & Quality Analysis

**Date:** 2026-12-22  
**Safety Confirmation:** `EXP01` (evaluated strictly read-only), existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Implementation Summary

- **`apps/api/app/models/schema.py`:** Added `LabEvaluation` (`lab_evaluations`).
- **`apps/api/alembic/versions/0004_lab_evaluations.py`:** Idempotent Alembic migration chained from `0003_lab_experiments_checkpoints`.
- **`apps/inference/training/eval_studio.py`:** Independent PyTorch evaluation engine (`evaluate_checkpoint`) with SHA-256 verification, tokenizer checksum validation, deterministic `torch.no_grad()` inference, real `eval_loss`, `perplexity`, `top1_accuracy`, `top5_accuracy`, `elapsed_seconds`, and `tokens_per_second`.
- **`apps/api/app/api/routes/lab.py`:** Admin-only endpoints (`require_admin` / `_require_admin_csrf`):
  - `GET /api/v1/lab/registry/evaluations`
  - `POST /api/v1/lab/registry/evaluations`
  - `GET /api/v1/lab/registry/evaluations/compare?a=&b=`
  - `GET /api/v1/lab/registry/evaluations/{evaluation_id}`
  - `POST /api/v1/lab/registry/evaluations/{evaluation_id}/archive`
- **`apps/api/tests/test_phase097_evaluations.py`:** Admin auth (`401`) and Alembic `0004` upgrade/downgrade tests.

---

## 2. Genuine Read-Only Evaluation of `EXP01` (`synthetic_controlled`)

- **Checkpoint SHA-256:** `92f198b85e51efd71c59fe8775da7929a820522a36626f60fd0443074d9e5726`
- **Tokenizer SHA-256:** `42bdd3c08de5ed7aa08e3b8552fecfb2770db23b4133550d8de043c34b089d83`
- **Global step:** `40` | **Device:** `cpu` | **Seed:** `42` | **Tokens:** `30`
- **Eval loss:** `5.290598` | **Perplexity:** `198.4621`
- **Top-1 / Top-5 accuracy:** `0.033333` / `0.033333`
- **Latency / Throughput:** `0.11s` / `272.73 tok/s`
- **Disclaimer:** Automatic language-model metrics on a tiny synthetic batch do not prove semantic understanding.

---

## 3. Regression Results

| Check | Result | Exit Code |
| --- | --- | --- |
| **Read-only `EXP01` `eval_studio` check** | Completed cleanly | `0` |
| **Backend pytest (`apps/api`)** | `35 passed in 52.04s` | `0` |
| **Frontend typecheck & build (`apps/web`)** | `tsc -b` passed; `vite build` built `1633` modules in `7.52s` | `0` |

---

## 4. Known Limitations

1. Execution trigger (`POST .../run`) dispatching async evaluation jobs to the worker process is not yet wired; `eval_studio.py` is currently invoked directly by the inference venv.
2. Frontend dedicated Evaluation Studio comparison charts are deferred to the UI polish phase.
