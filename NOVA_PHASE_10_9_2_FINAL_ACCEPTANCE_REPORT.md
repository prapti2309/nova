# N.O.V.A. — Phase 10.9.2 Final Acceptance Report
## Controlled SFT Learning-Rate Sweep (`1e-5`, `3e-5`, `1e-4`)

**Decision: `CONDITIONAL PASS`** — SFT pipeline and controlled LR sweep are fully verified; response quality remains limited by model scale (`725,664` params) and pretraining corpus size (`139 KB` literary prose). **`EXP05` remains the custom baseline; none of `exp09_*` are promoted to CONVERSE.**

---

## 1. Controlled LR Sweep Results (Fresh from `EXP05` `best.pt`, `150` steps, `50` unique CC0 examples, `10` held-out prompts)

| Run | Learning Rate | Final SFT Loss | Elapsed (CPU) | Unique Outputs | Diversity Ratio | EOS Stop Rate | `best.pt` SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `exp09_lr1e5` | `1e-5` | `6.338851` | `5.219s` | `3 / 10` | `0.30` | `0.00` | `8552b31c...` |
| `exp09_lr3e5` | `3e-5` | `5.834156` | `5.453s` | **`5 / 10`** | **`0.50`** | `0.00` | `b959bf8d...` |
| `exp09_lr1e4` | `1e-4` | **`4.603217`** | `7.234s` | `4 / 10` | `0.40` | **`0.70`** | `e19efffa...` |

## 2. Scientific Conclusion
- **Lower LRs (`1e-5`, `3e-5`)** underfit the SFT signal (`0%` EOS stop rate; responses remain anchored to `EXP05`'s `"I's a little tin. Darling"` prior).
- **`1e-4`** learns real EOS stopping (`70%`) and drops SFT loss cleanly (`6.34 → 4.60`), but outputs remain short fragments (`"I."`, `"I have been a ro."`).
- **Capacity & data conclusion:** Further LR tweaking on `725K` params will not yield conversational fluency. Genuine chat quality requires either **Option B** (compact pretrained model on a host with more RAM / Apple Silicon) or orders-of-magnitude larger custom pretraining + SFT data and GPU compute.
- **Preservation:** `EXP01`–`EXP08`, Tokenizer v2, and official Tokenizer v3 remain untouched.
