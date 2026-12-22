# N.O.V.A. — Phase 10.9.8 `EXP11` Final Decision

**Date:** 2026-12-22  
**Decision: `CONDITIONAL PASS` — DO NOT PROMOTE `EXP11` TO CONVERSE.**  
`EXP05` remains the custom baseline; `EXP01`–`EXP10` and Tokenizer v2/v3 remain untouched.

---

## 1. Execution Provenance
- **Dataset:** `variant_c.jsonl` (`1,584` examples, `CC BY-SA 3.0`, SHA-256 `26525a89ff859f766b5b3617cc8744892f9f09d9a40887da8ed7f84ed9a22e1b`)
- **Base Checkpoint:** `EXP05` `best.pt` (`e3acf458a19dac682f1568dbb60b5d546f24b4abb1cddf6285ac3aef3e654f6c`)
- **`EXP11` `best.pt` SHA-256:** `08c61efe52641d4dc598333b0ed948a89a6135635c1b7b35f3aeac982acd4dd5`
- **Training:** `1,000` steps, `lr=1e-4`, `seed=42`, `43.672s` CPU, `RAM: 1,700.4 → 1,528.0 MiB`

## 2. Three-Way Comparison (`EXP05` vs. `EXP10` vs. `EXP11`)

| Metric | `EXP05` (Baseline) | `EXP10` (Variant A, 2,000) | `EXP11` (Variant C, 1,584) |
| --- | ---: | ---: | ---: |
| **Held-out `val` SFT loss** | `6.640869` | **`5.169454`** | `5.258526` |
| **Held-out `test` SFT loss** | `6.613940` | **`5.128251`** | `5.233256` |
| **EOS stop rate (12 prompts)** | `0.000` | `0.583` | **`0.833`** (`10/12`) |
| **Unique outputs (12 prompts)** | **`6`** | `3` | `4` |
| **Greedy mode** | Literary loop | `"Bo"` / `"Man is string"` | `"The sal"` / `"The sy"` |

## 3. Final Conclusion
Rebalancing `classification` improved EOS stop rate (`58.3% → 83.3%`) and slightly improved diversity (`3 → 4`), **but** did not eliminate short fragmented mode-collapse outputs (`"The sal"`). This confirms that the primary ceiling is **model scale (`725K` params) and pretraining data (`139 KB`)**, not Dolly-15k category balance. **`EXP05` remains the custom baseline.**
