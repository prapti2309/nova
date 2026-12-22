# N.O.V.A. — Phase 10.6.11 `EXP04` Execution Report

**Date:** 2026-12-22  
**Exit Code:** `0` (`apps/inference/scripts/run_exp04.py`)  
**Status:** **Safely stopped at step `49` / `800` by the `< 400 MiB` RAM safeguard.** Atomic recoverable checkpoints saved (`best.pt` and `latest.pt`).  
**Safety Confirmation:** `EXP01`, `EXP02`, `EXP03`, Tokenizer v2, and all source corpora were untouched.

---

## 1. Execution Summary

- **Experiment ID:** `exp04` (`apps/inference/experiments/exp04/`)
- **Architecture:** `NovaTransformer` (`430,752` params, `vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `max_seq_len=64`)
- **Tokenizer v2 SHA-256:** `64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`
- **Best Checkpoint (`best.pt`) SHA-256:** `d157ad01456f96905adef148081526619b68983799da9c46dad44741dd742f1d`
- **Latest Checkpoint (`latest.pt`) SHA-256:** `f827764ddc6224102111ef95aad66ab4ff9468a6c88ecfed82ed7657d6f3e74a`
- **RAM Before / After:** `697.5 MiB` → `618.4 MiB` (mid-loop `cancel_check` triggered safely when free RAM dipped below `400 MiB`)
- **Steps / Tokens / Time:** `49` / `800` steps, `6,076` tokens, `11.969s` CPU

## 2. Full Split Evaluations (`best.pt`, step 49)

| Split | Tokens | Eval Loss | Perplexity | Top-1 Acc | Top-5 Acc | Throughput |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Full `val`** (`pg1952`, `pg43`) | `32,550` | **`4.755573`** | **`116.2302`** | `10.57%` | `25.87%` | `1,498.69 tok/s` |
| **Full `test`** (`pg21`, `pg2814`) | `58,838` | **`4.897839`** | **`133.9999`** | `8.90%` | `23.22%` | `2,668.75 tok/s` |
| **Shared `EXP03` set** (out-of-domain) | `1,116` | `5.717509` | `304.1462` | `3.76%` | `9.86%` | `5,936.17 tok/s` |

*(Metrics JSON: `NOVA_PHASE_10_6_11_EXP04_METRICS.json`.)*
