# N.O.V.A. — Phase 10.3 Report
## Controlled `SmolLM2-360M-Instruct` Q4_K_M CPU Benchmark (Blocked at Download / Runtime)

**Date:** 2026-12-22  
**Status:** **Blocked honestly before download/inference.** No model was silently substituted, and no weights were downloaded.  
**Safety Confirmation:** `EXP01`, `EXP02`, `NovaTransformer`, RAG evaluation reports (`08D`–`08E.2`), CONVERSE, and the real development database were untouched.

---

## 1. Resource & Runtime Preflight

- **Disk free:** `15.39 GB` (**PASS** — exceeds `2 GB` safeguard gate)
- **`llama_cpp` in `apps/inference/.venv`:** `False` (not installed)
- **`huggingface_hub` in `apps/inference/.venv`:** `False` (not installed)

---

## 2. Exact Download Blocker

- **Attempted URL:** `https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q4_k_m.gguf`
- **Result:** `Invoke-WebRequest : Entry not found` (file does not exist at that path)
- **File created:** None (`0` bytes)
- **Policy followed:** Did **not** silently switch to another repository, filename, quantisation, or model.

---

## 3. Recommended Unblock Step (Pending Approval)

1. Confirm the exact Hugging Face GGUF repository and filename (e.g. checking the repo file list for `HuggingFaceTB/SmolLM2-360M-Instruct-GGUF` or approving `bartowski/SmolLM2-360M-Instruct-GGUF`).
2. Approve installing a CPU-only `llama-cpp-python` wheel (or `llama.cpp` binary) in `apps/inference/.venv` so the downloaded GGUF can be loaded and benchmarked cleanly.
