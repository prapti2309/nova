# N.O.V.A. — Phase 10.3.1 Report
## Verified Model Download & CPU Runtime Setup

**Date:** 2026-12-22  
**Status:** **Complete.** Stopped before full benchmark and CONVERSE integration as instructed.  
**Safety Confirmation:** `EXP01`, `EXP02`, `NovaTransformer`, RAG evaluation artefacts (`08D`–`08E.2`), LAB, CONVERSE, and the real development database were untouched.

---

## 1. Environment & CPU Runtime (`apps/inference/.venv`)

- **Python:** `3.12.10` (Windows AMD64)
- **pip:** `26.3.1`
- **Wheel index:** `https://abetlen.github.io/llama-cpp-python/whl/cpu` (`--only-binary=:all:`, no CUDA, no source compilation)
- **Installed packages:**
  - `llama-cpp-python==0.3.38` (`llama_cpp_python-0.3.38-py3-none-win_amd64.whl`, `9.7 MB`)
  - `diskcache==5.6.4`
- **Import smoke test:** `llama_cpp_version: 0.3.38` (**exit code `0`**)
- **`huggingface_hub`:** Not installed (not required; used direct HTTPS download).

---

## 2. Verified Pinned Model Download

- **Repository:** `bartowski/SmolLM2-360M-Instruct-GGUF`
- **Pinned Revision:** `ddde4293f6050e8b81cca2ea2438c2fe444a0d5b`
- **File:** `apps/inference/pretrained/SmolLM2-360M-Instruct-Q4_K_M.gguf`
- **URL:** `https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF/resolve/ddde4293f6050e8b81cca2ea2438c2fe444a0d5b/SmolLM2-360M-Instruct-Q4_K_M.gguf`
- **Downloaded Size:** `270,590,880` bytes (~258.05 MiB)
- **Expected SHA-256:** `2fa3f013dcdd7b99f9b237717fa0b12d75bbb89984cc1274be1471a465bac9c2`
- **Actual SHA-256:** `2FA3F013DCDD7B99F9B237717FA0B12D75BBB89984CC1274BE1471A465BAC9C2`
- **Checksum Verification:** **`SHA256_MATCH=OK`** (exit code `0`)
