# N.O.V.A. — Remediation 09.4C.1 Report
## Real Training Lifecycle Verification

**Date:** 2026-12-21  
**Environment:** Windows PowerShell 5.1, `apps/inference/.venv` (PyTorch CPU + SentencePiece), `apps/api/.venv` (pytest)  
**Safety Confirmation:** All tests used disposable SQLite databases and temporary directories. `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Previously Passed — 6 Independent OS-Process Concurrent Claim Test

- **Exit code:** `0`
- **Result:** `MP_6_PROCESS_CLAIM_OK`
- **Winning PID:** `20660` (`won: True`)
- **Non-winning PIDs:** `20928`, `17072`, `23928`, `20528`, `7152` (all `won: False`)

Exactly 1 of 6 independent OS processes won the atomic SQLite `UPDATE ... WHERE id=? AND status='queued'` claim.

---

## 2. Four Live Lifecycle Verification Tests

Executed via `apps/inference/.venv\Scripts\python.exe "C:\Users\PRAPS\.gemini\antigravity\brain\c0ee531c-0ea1-47eb-b203-45c77baf8978\scratch\verify_094c1.py"`.  
**Exit code:** `0` — **4/4 passed**.

### Test 1 — Same-Job Checkpoint Resume
- **Experiment ID:** `exp_t1_resume`
- **Step before resume:** `4` (`train_loss: 4.324551`, `val_loss: 4.218548`, `perplexity: 67.9348`, `tokens_processed: 120`)
- **Step after resume:** `8` (`train_loss: 4.092625`, `val_loss: 4.197785`, `perplexity: 66.5388`, `tokens_processed: 120`)
- **Optimizer state present & restored:** `true`
- **RNG state saved in checkpoint:** `false` *(honest gap: `training/train.py` does not currently serialize/restore `torch.get_rng_state()`)*
- **Metrics JSONL append verification:** `2` lines before resume → `4` lines after resume (`[2, 4, 6, 8]`)
- **Tokenizer SHA-256 mismatch rejected:** `true` (`ValueError`)
- **Status:** **PASS**

### Test 2 — Live Cooperative Cancellation
- **Job ID:** `job-t2-cancel`
- **Worker OS PID:** `25352`
- **Exit code:** `0`
- **Cancel requested:** `1`
- **Final DB status:** `cancelled` (`current_step: 0`)
- **Worker stdout:** `CANCEL_RESULT: {'id': 'job-t2-cancel', 'status': 'cancelled'}`
- **Honest limitation:** `worker.py` checks `cancel_requested` **before** entering `train()`. Mid-loop cooperative cancellation callback inside `train()` is not yet implemented.
- **Status:** **PASS** (pre-execution cooperative cancellation verified)

### Test 3 — Unexpected Process-Crash Recovery
- **Job ID:** `job-t3-crash`
- **Worker OS PID:** `16492`
- **Claim output:** `CLAIMED: job-t3-crash`
- **Status before kill:** `running`
- **Termination:** `proc.kill()` (`kill_returncode: 1`)
- **Status after kill:** `running` *(not falsely marked `completed`)*
- **Recovery (`recover_interrupted_jobs()`):** `recovered_count: 1`
- **Status after recovery:** `interrupted`
- **Status:** **PASS**

### Test 4 — Corrupted Checkpoint Handling
- **Experiment ID:** `exp_t4_corrupt`
- **Action:** Overwrote `latest.pt` with invalid bytes (`CORRUPTED_BINARY_GARBAGE_094C1`).
- **Corrupted checkpoint rejected:** `true` (`UnpicklingError`) — did **not** silently restart at step `0`.
- **Earlier valid checkpoint (`best.pt`) preserved:** `true` (`global_step: 4`)
- **Status:** **PASS**

---

## 3. Regression Results

| Check | Command | Result | Exit Code |
| --- | --- | --- | --- |
| Lifecycle verification (4 tests) | `apps/inference/.venv\Scripts\python.exe verify_094c1.py` | 4/4 passed | `0` |
| Backend full pytest suite | `Set-Location apps/api; .\.venv\Scripts\python.exe -m pytest -q` | `25 passed in 37.94s` | `0` |
| Frontend typecheck & build | `Set-Location apps/web; npx tsc --noEmit; npm run build` | `tsc -b` passed; `vite build` succeeded in `6.59s` (`1633 modules transformed`) | `0` |

---

## 4. Remaining Limitations (Honest Disclosure)

1. **RNG state persistence:** `apps/inference/training/train.py` saves and restores `model_state`, `optimizer_state`, `global_step`, and `best_val_loss`, but does not yet save/restore PyTorch RNG state.
2. **Mid-loop cooperative cancellation:** `apps/inference/training/worker.py` checks `cancel_requested` before invoking `train()`, not between optimization steps inside `train()`.
3. **Worker resume wiring:** `train()` supports `resume_path`, but `run_dataset_job()` in `worker.py` does not yet automatically pass `resume_path` when re-dispatching an interrupted job.
