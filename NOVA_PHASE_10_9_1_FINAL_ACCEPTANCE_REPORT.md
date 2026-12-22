# N.O.V.A. — Phase 10.9.1 Final Acceptance Report
## Conversational Data Engineering & SFT Recovery (`EXP08`)

**Decision: `CONDITIONAL PASS`** — The SFT pipeline, assistant-only loss masking, EOS supervision, and diversity tracking are verified working; model quality remains far below conversational utility and is **NOT promoted to CONVERSE**.

---

## 1. `EXP07` Mode-Collapse Root Cause
- `EXP07` cycled only `12` examples for `10` full epochs (`120` steps) with a high LR (`5e-4`), collapsing onto the shortest single response (`"The sky is blue."`, `unique_outputs: 1/5`).

## 2. `EXP08` Recovery Run (from `EXP05` `best.pt`, never `EXP07`)
- **Masking unit test:** **`PASS`** (prompt tokens `-100`, assistant EOS `3` supervised).
- **Dataset:** `50` diverse CC0-1.0 examples across conversation, instructions, tech, reasoning, and uncertainty (shuffled).
- **Config:** `lr=1e-4`, `150` steps (`3` epochs), `seed=42`, CPU (`9.39s`).
- **`EXP08` `best.pt` SHA-256:** `bf1ea00771032e2f2da39d1997e54c6b52be1ad4d84531122f79d6c087abd752`
- **Final SFT loss:** `4.603217`
- **Held-out eval (`10` unseen prompts):**
  - **`unique_outputs`:** **`4 / 10`** (`diversity_ratio: 0.40`, improved over `EXP07`'s `1 / 5`)
  - **`eos_stop_rate`:** **`0.70`** (`7 / 10` stopped cleanly at `eos_id=3`)
  - **Honest quality:** Responses remain short literary/incomplete fragments (`"I."`, `"I have been a ro."`) — proving that genuine conversational intelligence requires substantially more pretraining data, model scale, and compute than `725K` params on a CPU-only 8 GB host.

## 3. Preservation
- `EXP01`–`EXP07`, Tokenizer v2, and official Tokenizer v3 remain completely untouched.
