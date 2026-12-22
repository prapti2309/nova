# N.O.V.A. — Phase 10.3.2 Report
## Controlled `SmolLM2-360M-Instruct` Q4_K_M CPU Benchmark

**Date:** 2026-12-22  
**Status:** **Blocked honestly at `llama_backend_init()`.** No outputs or metrics were fabricated.  
**Safety Confirmation:** `EXP01`, `EXP02`, `NovaTransformer`, RAG evaluation artefacts (`08D`–`08E.2`), LAB, CONVERSE, and the real development database were untouched.

---

## 1. Preflight Verification

- **Model file:** `apps/inference/pretrained/SmolLM2-360M-Instruct-Q4_K_M.gguf` (verified SHA-256 `2fa3f013dcdd7b99f9b237717fa0b12d75bbb89984cc1274be1471a465bac9c2`)
- **Runtime:** `llama-cpp-python==0.3.38` (`apps/inference/.venv`, CPU-only)
- **CPU:** `Intel64 Family 6 Model 69 Stepping 1, GenuineIntel` (`4` logical cores)
- **Configuration attempted:** `n_ctx=512`, `n_threads=4`, `n_batch=128`, `n_gpu_layers=0`

---

## 2. Exact Failure Captured

Command: `apps/inference/.venv\Scripts\python.exe apps/inference/scripts/bench_smollm2.py`  
**Exit code:** `1`

```text
Traceback (most recent call last):
  File "C:\Users\PRAPS\Desktop\gpt\apps\inference\scripts\bench_smollm2.py", line 142, in <module>
    main()
  File "C:\Users\PRAPS\Desktop\gpt\apps\inference\scripts\bench_smollm2.py", line 80, in main
    llm = llama_cpp.Llama(
          ^^^^^^^^^^^^^^^^
  File "C:\Users\PRAPS\Desktop\gpt\apps\inference\.venv\Lib\site-packages\llama_cpp\llama.py", line 208, in __init__
    llama_cpp.llama_backend_init()
OSError: [WinError -1073741795] Windows Error 0xc000001d
```

**Root Cause:** Windows error `0xc000001d` (`STATUS_ILLEGAL_INSTRUCTION`). The prebuilt `llama-cpp-python==0.3.38` Windows CPU wheel uses a CPU instruction set not supported by this host's Intel processor (`Family 6 Model 69`).

---

## 3. Recommendation for Phase 10.4 (Pending Approval)

1. **Investigate a different runtime / host:**
   - Option A: Use PyTorch CPU + Hugging Face `transformers` (already proven to run cleanly on this CPU with `torch 2.16.0+cpu` in Phase 08C) to evaluate `SmolLM2-360M-Instruct` in float16/bfloat16 or dynamic int8 without `llama_cpp` ISA issues.
   - Option B: Run the already-verified GGUF (`SmolLM2-360M-Instruct-Q4_K_M.gguf`) on a host with a compatible CPU / Apple Silicon / older AVX-only `llama.cpp` build.
2. Keep `SmolLM2-360M-Instruct-Q4_K_M.gguf` isolated in `apps/inference/pretrained/` until a compatible runtime is approved.
