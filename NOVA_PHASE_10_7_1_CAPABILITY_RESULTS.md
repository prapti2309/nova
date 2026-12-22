# N.O.V.A. — Phase 10.7.1 Capability Benchmark Results

- **Raw outputs:** `NOVA_PHASE_10_7_1_BENCHMARK_OUTPUTS.jsonl` (`12` fixed prompts × `2` models, greedy `temp=0.0`, `eos_id=3`, `max_new_tokens=32`).
- **`EXP04` (Tok v2):** `avg_bigram_repeat: 0.5457`, **`total_unk: 19`**.
- **`EXP05` (Tok v3):** **`avg_bigram_repeat: 0.5108`**, **`total_unk: 0`**.
- **Finding:** Tokenizer v3 eliminated `<unk>` artefacts and reduced repetition, but `EXP05` still loops on literary phrases (`"a little tin"`) and does not follow instructions — confirming the need for SFT + more diverse data/scale.
