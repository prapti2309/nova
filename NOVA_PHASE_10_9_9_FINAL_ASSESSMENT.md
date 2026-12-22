# N.O.V.A. — Phase 10.9.9 Final Assessment
## Custom Model Scaling & Training Strategy

**Date:** 2026-12-22  
**Decision: `CONDITIONAL`** — A larger, higher-diversity pretraining corpus is required before any further SFT; scaling beyond `~2M` params requires substantially more compute (e.g., MacBook Air M2 16 GB or GPU). **No training or code changes performed.**

---

## 1. Verified Protected Checksums
- **`EXP05` `best.pt` (baseline):** `e3acf458a19dac682f1568dbb60b5d546f24b4abb1cddf6285ac3aef3e654f6c`
- **`EXP10` `best.pt`:** `f9dcea98b2144a16b5d0884a0930d1915f26f754d24173b8c4fceb9abbce0fa1`
- **`EXP11` `best.pt`:** `08c61efe52641d4dc598333b0ed948a89a6135635c1b7b35f3aeac982acd4dd5`
- **Official Tokenizer v3:** `77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a` (`vocab=2,048`, `byte_fallback=True`)

---

## 2. Scaling Estimates (`FP32`, AdamW `~4×` Static State)

| Target Size | FP32 Weights | Grads + AdamW (`3×`) | Total Static State | Windows 4-Core CPU Feasibility |
| --- | ---: | ---: | ---: | --- |
| **`725K`** *(current `EXP05`)* | `2.77 MB` | `8.31 MB` | `11.08 MB` | **Fast** (`~1–3 min`) |
| **`~1M` params** | `~4 MB` | `~12 MB` | `~16 MB` | **Feasible** (`~5–10 min`) |
| **`~2M` params** | `~8 MB` | `~24 MB` | `~32 MB` | **Feasible (slow)** |
| **`~5M` params** | `~20 MB` | `~60 MB` | `~80 MB` | **Slow** — M2 / GPU recommended |

---

## 3. Direct Answers to All 8 Questions

1. **Is the current `NovaTransformer` architecture worth continuing?** **Yes** — RMSNorm, RoPE, causal MHA/GQA, SwiGLU, RNG resume, and assistant-masked SFT are all verified and clean.
2. **Is `725K` parameters too restrictive for conversational AI?** **Yes** — too small to hold broad syntax, world knowledge, and instruction-following simultaneously.
3. **Is the current pretraining corpus (`139 KB` literary prose) insufficient?** **Yes** — orders of magnitude too small and single-domain.
4. **Should we prioritise more data, more parameters, or better training methodology?** **#1 More diverse pretraining data** → **#2 Modest parameter scaling** → **#3 SFT only after coherent pretraining**.
5. **Is `64`-token context a major limitation?** **Yes** for multi-turn chat and RAG, **secondary** to pretraining data right now.
6. **Most realistic next milestone?** **Strategy D (Combined):** curate a multi-MB diverse pretraining corpus (`>= 1M–5M` tokens), then run `EXP12` (`~1M–2M` params, `max_seq_len=128`, reusing **Tokenizer v3**).
7. **Can the current Windows PC execute it reliably?** `~1M–2M` params on short runs: **yes** (with `< 400 MiB` RAM safeguard). Multi-million-token full pretraining: **no** (CPU throughput too slow).
8. **Should the MacBook Air M2 (16 GB) be considered?** **Yes** — significantly more RAM and Metal/MPS acceleration for future `EXP12+` runs or the verified `SmolLM2-360M-Instruct-Q4_K_M.gguf` (**Option B**).

---

## 4. Ranked Top 3 Priorities
1. **Acquire a much larger, diverse, permissively licensed pretraining corpus** (`>= 1M–5M` tokens across prose, Q&A, technical docs, and dialogue).
2. **Scale `NovaTransformer` modestly (`~1M–2M` params, `max_seq_len=128`)** with optional weight tying.
3. **Keep Option B (`SmolLM2-360M-Instruct-Q4_K_M.gguf`) ready** on a higher-RAM host (e.g. M2 16 GB) if the goal is immediate conversational utility for CONVERSE.
