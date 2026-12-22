# N.O.V.A. — Remediation 09.7.1 Report
## Real Evaluation Integration & Verification

**Date:** 2026-12-22  
**Safety Confirmation:** `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Real Held-Out Dataset Evaluation (`verify_0971_eval.py`)

Command: `apps/inference/.venv\Scripts\python.exe "C:\Users\PRAPS\.gemini\antigravity\brain\c0ee531c-0ea1-47eb-b203-45c77baf8978\scratch\verify_0971_eval.py"`  
**Exit code:** `0` — **`all_passed: true`**.

### Provenance
- **Evaluation Type:** `real_registered_dataset` (separate held-out TXT corpus, never reused training split)
- **Evaluation Dataset SHA-256:** `b1289d8f7cfb8e006eb2628fff82a2b88564ffdc5a82232c6c900304c18a43c1`
- **Checkpoint SHA-256:** `d6944e58ab06147b49b7818ad09d854de43cd73e597896580fcd089487e2496a`
- **Tokenizer SHA-256:** `482224a87c491beb7d6911c4b1aee5e34f94571aa1647cc74b1cc1ff07640b73`
- **Report SHA-256:** `c6a3a95ad853e1f3f987a5e78effbf9ecf6a0e04b0fb998a2b07cb079c2e676a`

### Real PyTorch Metrics (`global_step: 4`, `device: cpu`, `seed: 42`)
- **Token count:** `1890`
- **Eval loss:** `4.230037`
- **Perplexity:** `68.7197`
- **Top-1 accuracy:** `0.042328`
- **Top-5 accuracy:** `0.144444`
- **Elapsed / Throughput:** `0.391s` / `4833.76 tok/s`
- **Deterministic repeat match:** `true`
- **Disclaimer:** Automatic language-model metrics do not prove semantic understanding.

### Failure-Handling Checks
| Check | Result |
| --- | --- |
| `missing_ckpt` | `true` (`FileNotFoundError`) |
| `bad_ckpt_sha` | `true` (`ValueError`) |
| `bad_tok_sha` | `true` (`ValueError`) |
| `empty_eval` | `true` (`ValueError`) |

---

## 2. Regression Status
- **Backend pytest (`apps/api`):** `35 passed in 61.17s` (**exit code `0`**).

---

## 3. Remaining Limitations
1. Async worker dispatch (`POST .../run`) connecting the FastAPI `LabEvaluation` record to `eval_studio.py` remains an operational follow-up.
2. Dedicated rich Evaluation Studio charts in `LabPage.tsx` remain deferred to the UI polish phase.
