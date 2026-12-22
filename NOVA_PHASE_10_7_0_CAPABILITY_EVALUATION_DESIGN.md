# N.O.V.A. — Phase 10.7.0 Capability Evaluation Design

**Decision: `PASS — EVALUATION FRAMEWORK READY`.**  
Evaluation-only phase. No training, fine-tuning, or model modification performed.

- **Primary target:** `EXP05` `best.pt` (`e3acf458...`, `global_step: 800`, Tokenizer v3 `77142467...`, `vocab=2,048`)
- **Comparison baseline:** `EXP04` `best.pt` (`3138281a...`, `global_step: 800`, Tokenizer v2 `64863f13...`, `vocab=512`)
- **Primary decoding:** Deterministic greedy (`temperature=0.0`, `eos_id=3`, `max_new_tokens=32`, CPU-only)
- **Secondary decoding (reported separately):** Sampled (`temperature=0.8`, `top_k=20`, `repetition_penalty=1.2`, `seed=42`)
- **Per-prompt record:** exact prompt, exact raw output, token count, latency (s), termination reason (`eos` vs `max_tokens`), `<unk>` count, and 2-gram repetition ratio.
