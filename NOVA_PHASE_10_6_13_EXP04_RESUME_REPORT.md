# N.O.V.A. — Phase 10.6.13 `EXP04` Resume Report

**Date:** 2026-12-22  
**Exit Code:** `0` (`apps/inference/scripts/resume_exp04.py`)  
**Status:** **COMPLETED (`global_step: 49 → 800`, `cancelled: false`, `rng_restored: true`).**  
**Safety Confirmation:** `EXP01`, `EXP02`, `EXP03`, Tokenizer v2, and all source corpora remain untouched.

---

## 1. Resume Provenance & Resources

- **Resumed from:** `exp04/checkpoints/latest.pt` (verified SHA-256 `f827764d...`, `global_step: 49`)
- **Final `best.pt` SHA-256:** `3138281a8e6e3fff12abd666df7f2dcb2a51221539c514cca00870e4d4b051b5`
- **Final `latest.pt` SHA-256:** `29ecbae422ac6e712dec7d6d59dcc5783ea26bf012e041d0b0daccac69e7a22c`
- **RAM Before / After:** `1,347.8 MiB` → `2,139.9 MiB`
- **Resume segment:** `93,124` tokens processed in `297.875s` (~`4m 58s` CPU)
- **Metrics JSON:** `NOVA_PHASE_10_6_13_EXP04_FINAL_METRICS.json`

## 2. Final Evaluation (`best.pt`, step 800)

| Split | Tokens | Eval Loss | Perplexity | Top-1 Acc | Top-5 Acc |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Full `val`** (`pg1952`, `pg43`) | `32,550` | **`3.635574`** | **`37.9236`** | **`19.62%`** | **`45.16%`** |
| **Full `test`** (`pg21`, `pg2814`) | `58,838` | **`3.788376`** | **`44.1846`** | **`17.42%`** | **`42.35%`** |
| **Shared `EXP03` set** (out-of-domain) | `1,116` | `5.127161` | `168.5380` | `6.18%` | `24.64%` |
