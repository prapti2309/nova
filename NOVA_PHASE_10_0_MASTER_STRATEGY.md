# N.O.V.A. — Phase 10.0 Master Strategy
## Model Capability Audit, Compute Feasibility & Development Blueprint

**Date:** 2026-12-22  
**Status:** Planning & assessment complete. **Stopped before Phase 10.1 — awaiting approval.**  
**Safety Confirmation:** `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Executive Summary

Phase 09 proved that N.O.V.A.'s local LAB, training, checkpointing, hardware preflight, and evaluation infrastructure work end-to-end. However, **`EXP01` is strictly a pipeline smoke test**, not a conversational assistant: it has **`114,752` parameters**, was trained for **`40` steps** on **`4,960` tokens** (`6` unique deduplicated train lines), and produces incoherent continuations (`"N.O.V.A. is an" -> "s bef-onform, cross is ane"`).

To turn N.O.V.A. into a genuinely useful conversational AI on realistic budget/hardware, **Option B (Hybrid Development)** is recommended: preserve the custom `NovaTransformer` and LAB pipeline for reproducible small-scale R&D, while evaluating an explicitly separated, permissively licensed compact pretrained open-weight model (or quantized inference) as the capability baseline for CONVERSE.

---

## 2. Existing Model Capability Audit (`apps/inference/app/model.py`)

| Component | Status | Verified Implementation |
| --- | --- | --- |
| **Decoder-only Transformer** | Verified | `NovaTransformer` (RMSNorm, RoPE, causal MHA/GQA via `F.scaled_dot_product_attention(..., is_causal=True)`, SwiGLU) |
| **Weight tying (`tok_emb` / `lm_head`)** | Missing | Separate `self.tok_emb` and `self.lm_head` (ties would save parameters on small vocab models) |
| **KV cache for generation** | Missing | `generate()` recomputes full sequence on every token (`O(T²)` decode) |
| **Dropout / custom init** | Missing | Default PyTorch linear/embedding init, zero dropout |
| **Training loop (`train.py`)** | Verified | AdamW, grad accum, grad clipping, cosine LR schedule, RNG state persistence, mid-loop cancel callback, atomic checkpoints |
| **EXP01 baseline** | Verified (immutable) | `114,752` params, `40` steps, `train_loss: 2.458`, `val_loss: 2.341`, `4,960` tokens, `1.33s` CPU |

---

## 3. Hardware & Compute Feasibility (Measured on Current Host)

- **Host:** Windows 10 (`10.0.19045-SP0`), Intel 4 logical cores
- **RAM:** `7.92 GiB` total (`~1.07 GiB` available under load during Phase 09.5 snapshot)
- **Disk:** `237.89 GiB` total (`~20.01 GiB` free)
- **GPU / CUDA:** None (`torch 2.16.0+cpu`, `cuda_available: false`)

| Scenario | RAM / VRAM (Est.) | Feasibility on Current Host |
| --- | --- | --- |
| Tiny `NovaTransformer` (~115K params) | `< 100 MB` | **Feasible** (seconds) |
| ~1M param custom model | `< 200 MB` | **Feasible** (minutes–hours on small corpus) |
| ~10M param custom model | `~0.5–1.5 GB` | **Marginal** (slow CPU-only; days for meaningful corpus) |
| ~50M+ param pretraining from scratch | `> 2–4 GB` + GPU | **Not feasible** on this CPU-only host (requires external GPU) |
| Quantized inference of compact pretrained model (1B–3B, 4-bit) | `~1–2.5 GB` | **Feasible** on Apple Silicon / modern CPU / low-cost GPU |

---

## 4. Architecture Strategy Comparison

| Criterion | Option A: Custom From Scratch | Option B: Hybrid *(Recommended)* | Option C: Pretrained Only |
| --- | --- | --- | --- |
| **Ownership & Control** | 100% custom | High (custom R&D + separate baseline) | Lower |
| **Compute Cost** | Very high for real chat quality | Low / staged | Low |
| **Conversational Quality** | Very low without GPU + billions of tokens | High (via explicit baseline) + custom growth | High |
| **Preserves Phase 09 LAB** | Yes | **Yes** | Partially |

---

## 5. Recommended Dataset Strategy (To Verify Licenses Before Download)

1. **Pretraining / Small-Scale R&D:** Clean public-domain / CC0 / permissive corpora (e.g. Project Gutenberg public-domain texts, curated CC0 educational text) for small custom experiments (`exp02`+).
2. **Instruction Tuning (if external GPU or pretrained baseline is approved):** Permissively licensed open instruction datasets (verify exact dataset card license and commercial/redistribution terms before download — never assume public = unrestricted).
3. **Strict exclusion:** User conversations and private CONVERSE documents are **never** used for training.

---

## 6. Proposed Phase 10.1 Plan (Pending Approval)

1. **Model hygiene:** Optionally add weight tying, configurable dropout, and KV-cache generation to `NovaTransformer` (preserving backward compatibility with `EXP01`).
2. **Tokenizer v2:** Train a larger SentencePiece BPE tokenizer (`2048–4096` vocab) on a clean, verified multi-file CC0/public-domain corpus.
3. **Controlled experiment `exp02`:** Train a small `~1M` param `NovaTransformer` strictly on CPU with reproducible manifest, SHA-256 checksums, and held-out evaluation via `eval_studio.py`.
4. **Separate capability baseline decision:** Decide whether to add an explicitly isolated adapter for quantized local open-weight inference while keeping custom `NovaTransformer` training completely independent.

---

## 7. Decisions Requiring Your Approval Before Phase 10.1

1. Confirm **Option B (Hybrid)** vs. **Option A (Custom-only from scratch)**.
2. Confirm compute budget: stay **CPU-only local** (`~1M` param R&D) or allow **optional free/low-cost cloud GPU** for larger runs.
3. Confirm whether to proceed with **Phase 10.1** (`exp02` ~1M param custom run + tokenizer v2).
