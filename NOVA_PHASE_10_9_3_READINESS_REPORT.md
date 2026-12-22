# N.O.V.A. — Phase 10.9.3 Readiness Report
## SFT Experiment Audit, Capacity Assessment & Training Strategy

**Date:** 2026-12-22  
**Decision: `CONDITIONAL PASS`** — Pipeline determinism and capacity analysis are verified; genuine conversational quality requires either a larger permissively licensed conversational dataset + GPU/Apple Silicon compute, or Option B (compact pretrained model on a host with more RAM). **No training was started.**

---

## 1. SFT Experiment Audit (`EXP07`–`EXP09`)

| Experiment | Base Checkpoint | Dataset | LR | Steps | Final SFT Loss | Diversity | EOS Rate |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `EXP07` | `EXP05` `best.pt` | `12` examples | `5e-4` | `120` | `1.167835` | `1/5` (`0.20`) | `1.00` |
| `EXP08` | `EXP05` `best.pt` | `50` examples | `1e-4` | `150` | **`4.603217`** | `4/10` (`0.40`) | `0.70` |
| `exp09_lr1e5` | `EXP05` `best.pt` | `50` examples | `1e-5` | `150` | `6.338851` | `3/10` (`0.30`) | `0.00` |
| `exp09_lr3e5` | `EXP05` `best.pt` | `50` examples | `3e-5` | `150` | `5.834156` | `5/10` (`0.50`) | `0.00` |
| `exp09_lr1e4` | `EXP05` `best.pt` | `50` examples | `1e-4` | `150` | **`4.603217`** | `4/10` (`0.40`) | `0.70` |

**Why `EXP08` and `exp09_lr1e4` have identical loss (`4.603217`):** Identical `EXP05` `best.pt`, identical `50` shuffled examples, identical `seed=42`, identical `lr=1e-4`, and identical `150` steps — confirming **100% deterministic reproducibility** of `sft.py`.

---

## 2. Model Capacity Assessment (Estimates, FP32 + AdamW `~4×`)

| Target Size | Est. FP32 Weights | Est. Static Train State | CPU Feasibility (Current Host) |
| --- | ---: | ---: | --- |
| `725K` *(current `EXP05`)* | `2.77 MB` | `~11.1 MB` | Fast (`~1–3 min`) |
| `~1M` params | `~4 MB` | `~16 MB` | Feasible (`~5–10 min`) |
| `~2M` params | `~8 MB` | `~32 MB` | Feasible (slow) |
| `~5M` params | `~20 MB` | `~80 MB` | Very slow on 4-core CPU; GPU/M2 recommended |

---

## 3. Recommended Next Step (Awaiting Your Approval)

1. **Recommended:** Execute the **Option B Hybrid** conversational track on a host with `>= 4–8 GiB` free RAM (or MacBook Air M2 16 GB) using the already-verified `SmolLM2-360M-Instruct-Q4_K_M.gguf` (`SHA-256: 2fa3f013...`).
2. **Custom R&D alternative:** Approve acquiring a verified CC0/Apache-2.0 open instruction dataset (`1K–5K` examples) before running `EXP10` on `~1M`–`2M` params.

**Preservation:** `EXP01`–`EXP09`, Tokenizer v2, and official Tokenizer v3 remain untouched.
