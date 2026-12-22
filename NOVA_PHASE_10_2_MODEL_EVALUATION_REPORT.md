# N.O.V.A. — Phase 10.2 Report
## Compact Pretrained Model Evaluation & Hybrid Capability Track

**Date:** 2026-12-22  
**Strategy:** Option B — Hybrid (isolated from `app.model.NovaTransformer`, `EXP01`, `EXP02`, and CONVERSE).  
**Status:** Isolated adapter scaffolded; shortlist & licence analysis complete. **No large model weights were downloaded automatically** due to tight free RAM on this CPU-only host — stopped for explicit download approval before Phase 10.3.

---

## 1. Compact Permissively Licensed Candidate Shortlist

| Model | Publisher | Approx. Params | Licence | Type | Est. Q4_K_M Disk / RAM | Official Source |
| --- | --- | --- | --- | --- | --- | --- |
| **SmolLM2-360M-Instruct** *(Recommended first CPU test)* | HuggingFaceTB | ~360M | **Apache-2.0** | Instruct | ~0.25–0.3 GB / ~0.5–0.7 GB | `https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct` |
| **Qwen2.5-0.5B-Instruct** | Qwen | ~0.5B | **Apache-2.0** | Instruct | ~0.4 GB / ~0.8–1.0 GB | `https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct` |
| **SmolLM2-1.7B-Instruct** | HuggingFaceTB | ~1.7B | **Apache-2.0** | Instruct | ~1.0–1.1 GB / ~1.8–2.2 GB | `https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct` |
| **Qwen2.5-1.5B-Instruct** | Qwen | ~1.5B | **Apache-2.0** | Instruct | ~1.0 GB / ~1.8–2.2 GB | `https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct` |

*(All weights must be checked against the official repository `LICENSE` file at download time. None of these are automatically deployed into CONVERSE.)*

### Fresh Measured Host Availability (2026-12-22)
- **RAM:** `7.92 GiB` total / **`~1.37 GiB` free** (`82.0%` used, `win32_global_memory_status`)
- **Disk:** `237.89 GiB` total / **`~15.39 GiB` free** (`93.5%` used, `shutil.disk_usage`)
- **GPU:** `torch 2.16.0+cpu`, `cuda_available: false`

---

## 2. Isolated Environment Created

- **`apps/inference/pretrained/adapter.py`:** Defines `PretrainedModelSpec` and `PretrainedAdapter` protocol, completely isolated from `apps/inference/app/model.py` (`NovaTransformer`) and existing custom training scripts.
- **Preservation:** `EXP01`, `EXP02`, Tokenizer v2, RAG evaluation reports (`08D`–`08E.2`), and the real development database were untouched.

---

## 3. Recommended Phase 10.3 Action (Pending Approval)

1. Approve downloading **one** tiny quantized **Apache-2.0** model for controlled local CPU benchmarking:
   - **Recommended:** `SmolLM2-360M-Instruct` (`Q4_K_M` GGUF, ~0.25 GB disk, ~0.6 GB RAM) — safest fit for the current `7.92 GiB` RAM Windows CPU host.
2. Benchmark cold/warm load time, tokens/sec, peak RAM, and conversational/instruction/coding prompts in `apps/inference/pretrained/`.
3. Compare qualitatively against `EXP01` and `EXP02` while keeping CONVERSE routing unchanged until explicitly approved.
