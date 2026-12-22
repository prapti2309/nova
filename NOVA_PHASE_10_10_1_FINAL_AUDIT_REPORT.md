# N.O.V.A. — Phase 10.10.1 Pretraining Corpus Integrity & Leakage Audit

**Date:** 2026-12-22  
**Decision: `CONDITIONAL`** — Corpus integrity and checksums are valid, **but severe Dolly-15k cross-split contamination was detected** against `EXP10`'s `val.jsonl` (`92.0%`) and `test.jsonl` (`86.5%`). **No training was launched.**

---

## 1. Checksum Verification (`NOVA_PRETRAIN_CORPUS_V1`)
- `train.txt`: `3712ce0fe1b6b302bf1041c8589c0fd492b787779a24040f89c30ca4c57ac231` (**MATCH**)
- `val.txt`: `7ac479aafbd73182fec14d24071501ca587b6e6802004036ea739217f6e12ea6` (**MATCH**)
- `test.txt`: `9c4aa2a87e48a618b9f5c4e71aa6e1ee4f7864932b048f54069ee3b5ebc10202` (**MATCH**)

## 2. Exact Dolly-15k Contamination Measurements

| `EXP10` Split | Total Records | In `pretrain/train.txt` | `%` Leaked | In `pretrain/val.txt` | In `pretrain/test.txt` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `train.jsonl` | `2,000` | `1,795` | `89.8%` | `94` | `111` |
| **`val.jsonl`** | `176` | **`162`** | **`92.0%`** | `9` | `5` |
| **`test.jsonl`** | `178` | **`154`** | **`86.5%`** | `10` | `14` |

**Root Cause:** `build_pretrain_corpus_v1.py` sliced `databricks-dolly-15k.jsonl` sequentially (`90/5/5`), while `EXP10`/`EXP11` shuffled it with `random.Random(42)` before splitting.

## 3. Required Correction Before `EXP12`
Create a separate versioned **`NOVA_PRETRAIN_CORPUS_V2_CLEAN`** (preserving `V1` untouched) that excludes all `EXP10` `val.jsonl` (`176`) and `test.jsonl` (`178`) records from `train.txt` — retaining `~2.82M` clean tokens with **0.0%** leakage.

## 4. Licensing Reminder
- 7 Project Gutenberg works: **Public Domain**.
- `databricks/databricks-dolly-15k`: **`CC BY-SA 3.0`** (attribution & share-alike considerations apply to derived weights/datasets).
