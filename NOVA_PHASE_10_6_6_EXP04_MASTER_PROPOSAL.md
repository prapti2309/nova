# N.O.V.A. — Phase 10.6.6 `EXP04` Master Proposal

**Date:** 2026-12-22  
**Status:** **Stopped before downloading datasets, modifying `model.py`, or running `EXP04`. Awaiting approval.**

## Proposed `EXP04` Configuration
| Parameter | Value |
| --- | --- |
| **Experiment ID** | `exp04` (`apps/inference/experiments/exp04/`) |
| **Architecture** | Unchanged `NovaTransformer` (`vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `n_kv_heads=3`, `max_seq_len=64`, **`430,752` params**) |
| **Tokenizer** | Reuse **Tokenizer v2** (`64863f13...`) for direct comparability with `EXP02`/`EXP03` |
| **Target Corpus** | `100K–150K` tokens coherent multi-sentence CC0 / public-domain prose |
| **Training Steps / Tokens** | `max_steps=800`, `grad_accum_steps=4`, `seq_len=32` (~`100K` tokens processed) |
| **LR / Seed / Device** | `lr=1e-3` (cosine decay), `seed=42`, CPU-only |
| **Val Interval** | Every `100` steps + locked held-out test set |

## Resource Estimate (Current Windows CPU Host)
- **RAM:** `< 150 MB` RSS (`~1.7 MB` weights + `~6.9 MB` AdamW + grads). Safe on `~1.46 GiB` free RAM.
- **CPU Runtime:** ~`2–5` minutes estimated (extrapolated from `EXP03`'s `15.4s` for `160` steps × `grad_accum=2`).
- **Disk:** `< 10 MB` (corpus + checkpoints + metrics).

## Context Length Note
`max_seq_len=64` is short for multi-paragraph prose, but sufficient for `EXP04` to isolate **data scale** while remaining directly comparable to `EXP02` and `EXP03`. Consider `128–256` only in `EXP05`.

## Decisions Awaiting Approval
1. Approve acquiring a verified `100K–150K` token CC0 / public-domain corpus (or authoring locally).
2. Approve adding optional `eos_id` and `repetition_penalty` parameters to `NovaTransformer.generate()`.
3. Approve launching `EXP04` once the corpus manifest and `<unk>` check pass.
