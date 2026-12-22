# N.O.V.A. — Phase 10.9.4 Final Readiness Report
## Instruction Dataset Acquisition (`databricks-dolly-15k`) & `EXP10` Plan

**Date:** 2026-12-22  
**Decision: `PASS — READY FOR EXP10`.** Stopped cleanly before launching `EXP10` training.

---

## 1. Acquired & Prepared Dataset (`apps/inference/experiments/exp10/dataset/`)

- **Source:** `databricks/databricks-dolly-15k` (`https://huggingface.co/datasets/databricks/databricks-dolly-15k`)
- **Licence:** **`CC BY-SA 3.0`** (human-authored instruction/response pairs)
- **Raw file:** `13,085,339` bytes (`15,011` records), SHA-256 `2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec`
- **Filtered (no context blob, fits `max_seq_len=64` with zero truncation, deduplicated):** **`2,354` examples** (**`2,323` unique responses** — **`98.68%` unique!**)
- **Categories:** `open_qa: 1,294`, `classification: 654`, `brainstorming: 287`, `general_qa: 94`, `creative_writing: 25`

| Split | Count | Tokens (Tok v3) | Bytes | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| **`train` (85%)** | **`2,000`** | `93,517` | `326,146` | `497028ec...` |
| **`val` (7.5%)** | **`176`** | `8,114` | `28,264` | `9ebf9b0a...` |
| **`test` (7.5%)** | **`178`** | `8,209` | `28,898` | `23128263...` |

## 2. Proposed `EXP10` Plan (Pending Approval)
- **Base checkpoint:** **`EXP05` `best.pt`** (`e3acf458...`, `725,664` params, Tokenizer v3 `77142467...`)
- **Config:** `lr=1e-4`, `max_steps=1000` (`0.5` epoch over `2,000` real human-authored examples), `seed=42`, CPU-only (`~1–2 min`, `< 200 MB` RAM)
- **Evaluation:** Held-out `val`/`test` SFT loss + 12-prompt capability benchmark + unique-output diversity ratio vs. `EXP05`.

**Stopped here as instructed. Ready for your approval to launch `EXP10`.**
