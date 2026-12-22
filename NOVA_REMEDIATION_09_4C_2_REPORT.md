# N.O.V.A. — Remediation 09.4C.2 Report
## Training Lifecycle Completion

**Date:** 2026-12-21  
**Environment:** Windows PowerShell 5.1, `apps/inference/.venv` (PyTorch CPU + NumPy + SentencePiece), `apps/api/.venv` (pytest)  
**Safety Confirmation:** All tests used disposable SQLite databases and temporary directories. `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Changes Implemented

### `apps/inference/training/train.py`
- Added `_capture_rng_state()` and `_restore_rng_state()` preserving PyTorch CPU RNG state, CUDA RNG states (when CUDA is available), Python `random` state, and NumPy RNG state (when available).
- Stored `"rng_state"` inside every checkpoint written by `train()`.
- Restored `"rng_state"` on `resume_path` when present (preserving compatibility with older checkpoints without `"rng_state"`) and returned `"rng_restored": bool` in the summary.
- Added optional `cancel_check: Callable[[], bool] | None = None` to `train()`:
  - Checked between optimization steps (after `optimizer.step()`).
  - Saves a recoverable atomic `latest.pt` checkpoint and appends the metric record before breaking out of the loop.
  - Returns `"cancelled": True` and the actual completed `"final_step"`.

### `apps/inference/training/worker.py`
- Added `_is_cancel_requested(db_path, job_id)` and wired it into `run_dataset_job()` via `cancel_check`.
- Added `_find_valid_checkpoint(ckpt_dir, expected_tokenizer_sha256)` checking `latest.pt` → `best.pt` and skipping corrupted checkpoints safely without overwriting them.
- Added `requeue_resumable_jobs(db_path, checkpoint_root)` which requeues `interrupted` jobs **only** when a valid checkpoint exists; otherwise keeps them `interrupted` with a clear `failure_reason`.
- Updated `run_dataset_job()` to reuse an existing verified `tok.model` instead of retraining unnecessarily and pass `resume_path` to `train()`.

---

## 2. Real Integration Test Results (`verify_094c2.py`)

Command: `apps/inference/.venv\Scripts\python.exe "C:\Users\PRAPS\.gemini\antigravity\brain\c0ee531c-0ea1-47eb-b203-45c77baf8978\scratch\verify_094c2.py"`  
**Exit code:** `0` — **4/4 passed**.

| Test | Key Evidence | Status |
| --- | --- | --- |
| **A. RNG deterministic resume** | `rng_keys_saved: ["numpy", "python", "torch_cpu"]`, `rng_restored: true`, uninterrupted 6-step loss `4.188099` vs. resumed 3→6 step loss `4.188099`, `max_weight_diff: 0.0` | **PASS** |
| **B. Mid-loop cooperative cancellation** | `configured_max_steps: 12`, stopped at `final_step: 4`, `cancelled_flag: true`, `latest.pt` reloaded at `global_step: 4` | **PASS** |
| **C. Automatic interrupted-job resume** | `job-c-auto-resume`: `run1_step: 3`, marked `interrupted`, `requeue_result: {requeued: 1, skipped: 0}`, `run2_resumed_from: "latest.pt"`, `run2_rng_restored: true`, `run2_final_step: 6`, `metrics_lines: 4` | **PASS** |
| **D. Corrupted latest checkpoint fallback** | `job-d-fallback`: corrupted `latest.pt` skipped, `requeue_result: {requeued: 1, skipped: 0}`, `resumed_from: "best.pt"`, `final_status: "completed"`, `final_step: 6` | **PASS** |

---

## 3. Regression Results

- **Backend pytest suite (`apps/api`):** `25 passed in 45.95s` (exit code `0`)
- **Frontend typecheck & build (`apps/web`):** `tsc -b` passed; `vite build` succeeded in `10.09s` (`1633 modules transformed`, exit code `0`)

---

## 4. Remaining Limitations

1. **Older checkpoints without `rng_state`:** Backwards compatible (restores model + optimizer + step), with `rng_restored: false` reported explicitly.
2. **CUDA RNG:** Captured/restored conditionally when `torch.cuda.is_available()` is `True`; CPU-only verified on this machine.
3. **Worker loop orchestration:** `run_dataset_job()` and `requeue_resumable_jobs()` are verified functions; a long-running daemon supervisor with lease heartbeats and max-retry caps remains an operational follow-up.
