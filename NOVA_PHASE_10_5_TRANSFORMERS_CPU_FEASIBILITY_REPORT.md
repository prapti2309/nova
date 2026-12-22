# N.O.V.A. — Phase 10.5 Report
## `SmolLM2-360M-Instruct` Transformers CPU Feasibility

**Date:** 2026-12-22  
**Status:** **Blocked at the `2.5 GiB` available-RAM gate.** No weights were downloaded, `transformers` was not installed, and loading was not forced.  
**Safety Confirmation:** `SmolLM2-360M-Instruct-Q4_K_M.gguf`, `llama-cpp-python==0.3.38`, `EXP01`, `EXP02`, `NovaTransformer`, RAG evaluation artefacts, LAB, CONVERSE, and the real development database were untouched.

---

## 1. Fresh Measured Preflight (`apps/inference/.venv`)

| Check | Measured Value | Gate | Result |
| --- | --- | --- | --- |
| **PyTorch** | `2.16.0+cpu` | Preserve existing | **PASS** |
| **`transformers` installed** | `False` | Check before install | Not installed |
| **Total RAM** | `7.92 GiB` | — | Info |
| **Available RAM** | **`1.46 GiB`** (`81%` load) | **`>= 2.50 GiB`** | **BLOCKED** |
| **Disk free** | `15.71 GiB` | Sufficient | **PASS** |

---

## 2. Why Loading Was Stopped

`HuggingFaceTB/SmolLM2-360M-Instruct` (`model.safetensors`, ~724 MB in BF16/FP16) requires additional RAM for Python, PyTorch, tokenizer, activations, and KV cache — and an implicit FP32 cast would double weight memory to ~1.45 GB alone. With only **`1.46 GiB`** available RAM, attempting to load it would risk heavy swapping or OOM.

---

## 3. Recommended Next Options

1. **Free RAM** (close unrelated apps until `>= 2.5 GiB` is available) and re-run Phase 10.5.
2. **Use an alternate host** (e.g. a machine with `>= 8–16 GiB` free RAM or Apple Silicon) to run the already-verified `SmolLM2-360M-Instruct-Q4_K_M.gguf` (`270,590,880` bytes, SHA-256 `2fa3f013...`).
3. **Continue custom R&D track** on CPU-only `NovaTransformer` (`EXP02` uses `< 100 MB` RAM).
