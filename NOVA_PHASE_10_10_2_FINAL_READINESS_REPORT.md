# N.O.V.A. — Phase 10.10.2 Final Readiness Report
## `NOVA_PRETRAIN_CORPUS_V2_CLEAN` (`3,143,633` Tokens, `0` Leakage, `0` `<unk>`)

**Date:** 2026-12-22  
**Decision: `READY`** — All `354` held-out `EXP10` `val`/`test` Dolly-15k records removed from every split, independently verified **`0` exact leakage across all 3 splits**, and `V1` + `EXP01`–`EXP11` untouched. **No training was launched.**

---

## 1. Split Summary (`apps/inference/experiments/pretrain_corpus_v2_clean/`)

| Split | Bytes | Tokens (Tok v3) | `<unk>` Tokens | Held-out Leakage | SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| **`train`** | `7,513,068` | **`2,823,792`** | **`0`** | **`0`** | `ff42c6dec8ff74627c26a827af6da6363eee6bc68d376d49bc758952c817ae4c` |
| **`val`** | `395,576` | **`151,226`** | **`0`** | **`0`** | `9d0f726bd0358bf9feb41c02fe64cf3c6593a30e18dcce4d8a8239e1668bb458` |
| **`test`** | `455,944` | **`168,615`** | **`0`** | **`0`** | `fb7d5b34a64a70763e464104b08d16ad3554611b078a5c22448839fa8c53dfb1` |
| **Total** | **`8,364,588`** | **`3,143,633`** | **`0`** | **`0`** | — |

## 2. Exclusion & V1 → V2 Comparison
- **Excluded unique held-out keys (`EXP10` `val` + `test`):** `354`
- **Dolly records removed:** **`354`** (exact match) | **Retained:** `14,657`
- **Total tokens:** `3,160,310` (`V1`) → **`3,143,633` (`V2_CLEAN`, `-16,677` tokens)**
- **Tokenizer v3 SHA-256:** `77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a` (`vocab=2,048`, `byte_fallback=True`)
- **Licences:** 7 Project Gutenberg works (**Public Domain**) + `databricks-dolly-15k` (**`CC BY-SA 3.0`**).

**Stopped cleanly here awaiting your explicit approval for `EXP12`.**
