# N.O.V.A. — Phase 10.4 Report
## Legacy Intel ISA Compatibility Investigation

**Date:** 2026-12-22  
**Status:** **Root cause confirmed; local source compilation blocked by missing C++ toolchain.** Stopped without installing large toolchains or modifying existing environments.  
**Safety Confirmation:** `SmolLM2-360M-Instruct-Q4_K_M.gguf`, `EXP01`, `EXP02`, `NovaTransformer`, RAG evaluation artefacts, LAB, CONVERSE, and the real development database were untouched.

---

## 1. Measured CPU Instruction Support (`kernel32.IsProcessorFeaturePresent`)

| Instruction Set | Supported |
| --- | --- |
| `SSE3` | **`True`** |
| `SSSE3` | **`True`** |
| `SSE4.1` | **`True`** |
| `SSE4.2` | **`True`** |
| `AVX` | **`True`** |
| `AVX2` | **`True`** |
| **`AVX-512F`** | **`False`** |

**Conclusion:** The host supports up to `AVX2` and lacks `AVX-512F`. The prebuilt `llama-cpp-python==0.3.38` wheel (`llama_cpp_python-0.3.38-py3-none-win_amd64.whl`) triggers `0xc000001d` (`STATUS_ILLEGAL_INSTRUCTION`) during `llama_backend_init()`.

---

## 2. Available Build Tools

- `cmake`: `None`
- `cl` (MSVC): `None`
- `gcc`: `None`

Source compilation of `llama.cpp` / `llama-cpp-python` targeting `AVX2`-only is therefore **not possible** without installing a multi-GB C++ build toolchain (Visual Studio Build Tools + CMake).

---

## 3. Recommended Next Options (Pending Approval)

1. **Option A (Zero-toolchain, recommended):** Use **PyTorch CPU (`torch 2.16.0+cpu`) + Hugging Face `transformers`** (already verified compatible with this CPU in Phase 08C) to evaluate `HuggingFaceTB/SmolLM2-360M-Instruct` without `llama.cpp` ISA mismatches.
2. **Option B:** Use an official **AVX2-targeted** prebuilt `llama.cpp` release binary (if available and verified) or run the existing pinned GGUF on a newer CPU / Apple Silicon host.
