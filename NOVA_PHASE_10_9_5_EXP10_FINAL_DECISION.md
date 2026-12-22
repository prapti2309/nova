# N.O.V.A. — Phase 10.9.5 `EXP10` Final Decision

**Date:** 2026-12-22  
**Decision: `CONDITIONAL PASS` — DO NOT PROMOTE `EXP10` TO CONVERSE.**  
`EXP05` remains the custom baseline; `EXP01`–`EXP09` and Tokenizer v2/v3 remain untouched.

---

## 1. Provenance & Execution
- **Dataset:** `databricks/databricks-dolly-15k` (**`CC BY-SA 3.0`**; note separate licensing/redistribution review applies to checkpoints trained on `CC BY-SA 3.0` data)
- **Raw SHA-256:** `2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec`
- **Base Checkpoint:** `EXP05` `best.pt` (`e3acf458a19dac682f1568dbb60b5d546f24b4abb1cddf6285ac3aef3e654f6c`)
- **`EXP10` `best.pt` SHA-256:** `f9dcea98b2144a16b5d0884a0930d1915f26f754d24173b8c4fceb9abbce0fa1`
- **Training:** `1,000` steps, `lr=1e-4`, `seed=42`, `52.094s` CPU, `RAM: 1,534.7 → 1,336.0 MiB`
- **Full metrics JSON:** `NOVA_PHASE_10_9_5_EXP10_METRICS.json`

## 2. Side-by-Side Comparison (`EXP05` vs. `EXP10`)

| Metric | `EXP05` (Baseline) | `EXP10` (Dolly-15k SFT) | Delta |
| --- | ---: | ---: | --- |
| **Held-out `val` SFT loss** (`3,177` tok) | `6.640869` | **`5.169454`** | **`-1.4714` nats** |
| **Held-out `test` SFT loss** (`3,250` tok) | `6.613940` | **`5.128251`** | **`-1.4857` nats** |
| **EOS stop rate (12 prompts)** | `0.000` | **`0.583`** | `+0.583` |
| **Unique outputs (12 prompts)** | **`6`** | `3` | `-3` (regression) |

## 3. Honest Failure Analysis & Recommendation
- **`EXP10`** genuinely learned the instruction/EOS format and slashed held-out SFT loss by **`~1.48` nats**, **but** greedy generation collapsed onto `"Bo"` / `"Man is string"` due to `classification` pairs in the short `fit64` subset combined with `725K` params.
- **Promotion recommendation:** **Keep `EXP05` as the custom baseline**; do **not** promote `EXP10` to CONVERSE.
