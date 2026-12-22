# N.O.V.A. — Phase 10.6.14 `EXP05` Master Proposal

**Status:** Proposal only — **stopped cleanly, awaiting approval.** No Tokenizer v3 training, architecture changes, or `EXP05` execution performed.

- **Single controlled variable:** Upgrade **only** the tokenizer to **Tokenizer v3** (`SentencePiece BPE`, `vocab_size=2,048`, `byte_fallback=True`, trained on `exp04/corpus_v3/train.txt` only — zero val/test leakage).
- **Model:** Keep `dim=96, n_layers=3, n_heads=3, max_seq_len=64` unchanged (`725,664` untied params, `2.77 MB` fp32).
- **Dataset:** Reuse verified document-isolated `exp04/corpus_v3/` (`train`: 3 docs, `val`: 2 docs, `test`: 2 docs).
- **Training:** `max_steps=800`, `grad_accum_steps=4`, `seq_len=32`, `lr=1e-3`, `seed=42`, CPU-only (~5–7 min, `< 200 MB` RAM).
- **Note:** Because vocabulary changes (`512 → 2,048`), compare `EXP05` against `EXP04` using **bytes-per-token / bits-per-byte (BPB)** and qualitative `<unk>`-free generation, **not** raw per-token perplexity.
