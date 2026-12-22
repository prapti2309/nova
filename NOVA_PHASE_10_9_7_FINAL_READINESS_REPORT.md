# N.O.V.A. — Phase 10.9.7 `EXP11` Dataset Rebalancing Study

**Date:** 2026-12-22  
**Status:** **Complete — stopped cleanly before `EXP11` training.**  
**Safety Confirmation:** `EXP01`–`EXP10`, Tokenizer v2/v3, and original `exp10/dataset/` (`val.jsonl`, `test.jsonl`) remain untouched.

---

## 1. Variant Comparison (`apps/inference/experiments/exp11/datasets/`, `CC BY-SA 3.0`)

| Variant | Count | Unique Responses | Total Tokens | Mean Resp Tok | `< 5` Tok | `< 10` Tok | SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **A — Original** | `2,000` | `1,972` | `93,517` | `18.04` | `9.3%` | `26.5%` | `497028ec...` |
| **B — No `classification`** | `1,434` | `1,412` | `64,909` | **`18.93`** | **`8.4%`** | `28.5%` | `eb74c78c...` |
| **C — Balanced (`cls` cap 150)** | **`1,584`** | **`1,561`** | `72,621` | `18.67` | `8.5%` | `27.5%` | `26525a89...` |

## 2. Key Finding
Removing `classification` only shifts mean response length from `18.04 → 18.93` tokens (`< 5` tok: `9.3% → 8.4%`). Roughly `27–28%` of remaining `open_qa`/`general_qa` examples in the `fit64` subset are also `< 10` tokens — confirming that **dataset imbalance alone is not the sole cause** of `EXP10`'s flat `5.355`-nat entropy distribution.

## 3. Recommendation for `EXP11` (Pending Approval)
- Use **Variant C (`variant_c.jsonl`, `1,584` examples, `seed=42`)** to preserve category diversity while preventing `classification` from dominating.
- Hold `EXP05` `best.pt`, Tokenizer v3, `max_seq_len=64`, and the `12`-prompt benchmark constant so the intervention is strictly controlled.

**Stopped cleanly here awaiting your explicit approval to launch `EXP11`.**
