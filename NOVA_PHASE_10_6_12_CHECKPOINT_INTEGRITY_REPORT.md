# N.O.V.A. — Phase 10.6.12 Checkpoint Integrity Report

| File | Bytes | SHA-256 | Step | `best_val_loss` | Optimizer State | RNG Keys | Tokenizer SHA-256 |
| --- | ---: | --- | ---: | ---: | --- | --- | --- |
| `best.pt` | `5,218,633` | `d157ad01...` | `49` | `4.835222` | `true` | `numpy`, `python`, `torch_cpu` | `64863f13...` |
| `latest.pt` | `5,218,633` | `f827764d...` | `49` | `4.835222` | `true` | `numpy`, `python`, `torch_cpu` | `64863f13...` |

## Dataset / Evaluation Token Count Reconciliation (Exact Match)
- `pack_sequences(ids, seq_len=32)` drops the remainder and `y = b[:, 1:]` yields **`31` target tokens per sequence**:
  - `val`: `33,612 // 32 = 1,050` sequences × `31` = **`32,550`** evaluated tokens (**exact match**).
  - `test`: `60,740 // 32 = 1,898` sequences × `31` = **`58,838`** evaluated tokens (**exact match**).
- No contamination, no dropped documents, and document-level isolation remains 100% intact.
