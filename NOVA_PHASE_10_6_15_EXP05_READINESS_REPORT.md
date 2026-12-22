# N.O.V.A. — Phase 10.6.15 `EXP05` Readiness Report

**Decision: `CONDITIONAL PASS`** — Ready once `byte_fallback: bool = False` is added to `TokenizerConfig` / `train_tokenizer()` in `apps/inference/training/tokenizer.py`. No training or tokenizer modification occurred in this read-only gate.

---

## 1. Key Findings
- **`training/tokenizer.py`:** `has_byte_fallback_param: False` — must be added as an optional flag (default `False` to preserve backwards compatibility).
- **Model & resource audit (`vocab_size=2,048`, `dim=96`, `n_layers=3`, `n_heads=3`, `max_seq_len=64`):**
  - Total params (untied): **`725,664`** (`tok_emb` `196,608` + `lm_head` `196,608` + body `332,448`)
  - FP32 weights: **`2.77 MB`** | AdamW + grads (`3×`): **`8.31 MB`** | Est. checkpoint: **`~8.8 MB`**
  - CPU-only `800`-step run: **Feasible** (`~5–7 min`, `< 200 MB` RSS).
- **Corpus suitability:** `corpus_v3/train.txt` (`139,397` UTF-8 bytes, `89` unique chars) is sufficient to validate the **Tokenizer v3 + BPB** upgrade on literary English, though it lacks technical/code prose.
