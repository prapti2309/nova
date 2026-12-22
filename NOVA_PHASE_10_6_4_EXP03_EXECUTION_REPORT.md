# N.O.V.A. — Phase 10.6.4 `EXP03` Execution Report

**Date:** 2026-12-22  
**Exit Code:** `0` (`apps/inference/scripts/run_exp03.py`)  
**Safety Confirmation:** `EXP01`, `EXP02`, Tokenizer v2, `NovaTransformer`, `SmolLM2` GGUF, RAG evaluation reports, LAB, CONVERSE, and the real development database were untouched.

---

## 1. Configuration & Provenance

- **Experiment ID:** `exp03` (`apps/inference/experiments/exp03/`)
- **Architecture:** Unchanged `NovaTransformer` (`vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `n_kv_heads=3`, `max_seq_len=64`, **`430,752` params**)
- **Tokenizer:** Reused `EXP02` **Tokenizer v2** (verified SHA-256 `64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`)
- **Dataset:** `nova-exp03-unique-cc0` (`CC0-1.0`, locally authored, `contains_user_data: false`, `overlap_count: 0`)
  - Train: `102` unique sentences (`c57f2e28377abbd944726f72483dda1e18456d1251c0bd7bc435aef9c41f68db`)
  - Held-out eval: `32` unique sentences (`d0bac58303f0646149df6e04f9df6a9083c8487d6c4c52d731b0f05c773b2f39`)
- **Best Checkpoint (`best.pt`) SHA-256:** `169b97112aceca6148c98c9b0b1c24c2cec7bbb51cbd0ca42e101d0ed1d2fdc5`
- **Available RAM:** `935.7 MiB` before → `635.1 MiB` after

---

## 2. Results

- **Training (`160` steps, `9,920` tokens, `15.438s` CPU):** `train_loss: 4.166917`
- **Held-out Eval (`1,116` tokens, `2,742.01 tok/s`, `0.407s`):**
  - `eval_loss`: **`4.912665`**
  - `perplexity`: **`136.0013`**
  - `top1_accuracy`: **`0.12276`** (`12.28%`)
  - `top5_accuracy`: **`0.271505`** (`27.15%`)
- **Metrics JSON:** `NOVA_PHASE_10_6_4_EXP03_METRICS.json`

## 3. Raw Generated Samples (Honest Qualitative Assessment)

- `"Language models predict"` → `"etect uns. Et reest. urorings."`
- `"Checkpoints store model"` → `"s safeldamteest. urorings."`
- `"Retrieval-augmented generation"` → `". uns. Emteest. urorings."`

**Honest Assessment:** Strong statistical improvement over `EXP02`, but outputs remain incoherent and show suffix repetition (`"est. urorings."`). `430K` params trained on `< 10K` tokens is **not** conversationally capable.
