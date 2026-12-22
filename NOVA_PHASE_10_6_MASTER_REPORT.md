# N.O.V.A. — Phase 10.6 Master Report
## Custom `NovaTransformer` Capability Audit & Controlled `EXP03` Proposal

**Date:** 2026-12-22  
**Status:** **Read-only audit & proposal complete. Stopped before `EXP03` training — awaiting approval.**  
**Safety Confirmation:** `EXP01`, `EXP02`, Tokenizer v2, `NovaTransformer`, `train.py`, `SmolLM2` GGUF, RAG evaluation reports (`08D`–`08E.2`), LAB, CONVERSE, and the real development database were untouched.

---

## 1. Phase 10.6.0 — Read-Only Custom Model Audit

| Component | Current State | Limitation / Finding |
| --- | --- | --- |
| **`NovaTransformer` (`app/model.py`)** | RMSNorm, RoPE, causal MHA/GQA, SwiGLU | No weight tying (`tok_emb` / `lm_head` separate), no dropout, no KV cache, `generate()` has no EOS stop condition |
| **Training loop (`training/train.py`)** | AdamW, grad accum, clipping, cosine LR, RNG state, mid-loop cancel, atomic checkpoints | Works reliably on CPU |
| **`EXP01` (immutable)** | `114,752` params, `40` steps, `4,960` tokens (`6` unique lines) | Smoke test only (`val_loss: 2.341`) |
| **`EXP02` (immutable)** | `430,752` params, `vocab_size=512`, `40` steps, `2,480` tokens | Only `20` unique train lines repeated `8×` (`eval_loss: 6.284`, `perplexity: 536.113`) |

---

## 2. Phase 10.6.1 — Dataset Strategy (No External Downloads)

- Replace `EXP02`'s heavily repeated `20` lines with **100+ unique, non-duplicated CC0-1.0 locally authored** sentences covering general explanations, simple Q&A, concise instructions, and basic technical concepts.
- Maintain a **strictly disjoint** held-out eval split (`>= 30` unique lines) with SHA-256 manifests and zero user/private data.
- Reuse **`EXP02`'s verified Tokenizer v2** (`SHA-256: 64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`) so `EXP03` loss/perplexity are **directly comparable** to `EXP02`.

---

## 3. Phase 10.6.2 — Architecture Review

- **Keep `NovaTransformer` unchanged for `EXP03`** to isolate the effect of **better data + longer training** from architectural changes and preserve full checkpoint compatibility.
- Candidate future enhancements (deferred until after `EXP03`): optional weight tying (saves `49,152` params at `vocab=512, dim=96`), optional EOS stop token in `generate()`, and optional dropout.

---

## 4. Phase 10.6.3 — Resource Plan (Measured Host)

- **Host:** Windows 10, `4` logical CPU cores, `7.92 GiB` RAM (`~1.46 GiB` free), `15.71 GiB` free disk, `torch 2.16.0+cpu`.
- **Estimated `EXP03` footprint:** `430,752` fp32 params (`~1.7 MB` weights, `~6.9 MB` AdamW + grads, `< 100 MB` total RSS). Well within safe limits (`< 10%` of free RAM).

---

## 5. Phase 10.6.4 — Controlled `EXP03` Proposal (Pending Approval)

- **Experiment ID:** `exp03` (`apps/inference/experiments/exp03/`)
- **Architecture:** Identical to `EXP02` (`vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `n_kv_heads=3`, `max_seq_len=64`, `430,752` params)
- **Tokenizer:** Reuse `EXP02` Tokenizer v2 (`64863f13...`) for direct comparability
- **Training:** `max_steps=160`, `val_interval=20`, `lr=1e-3`, `grad_accum_steps=2`, `seed=42`, CPU-only
- **Estimated runtime:** ~15–25 seconds on CPU
- **Evaluation:** Held-out `eval_studio.py` (`eval_loss`, `perplexity`, `top1_accuracy`, `top5_accuracy`, `tokens_per_second`) + fixed prompt continuation samples compared directly against `EXP02`

**Waiting for your approval to execute `EXP03`.**
