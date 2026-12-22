# N.O.V.A. — Phase 10.9 Final Acceptance Report (SFT & Conversational Pipeline)

**Status:** **Pipeline complete and verified; conversational quality honestly gated (NOT promoted to CONVERSE).**

## 1. SFT Implementation (`apps/inference/training/sft.py`)
- Real **assistant-only loss masking** (`labels = -100` on `User:` prompt tokens; cross-entropy computed strictly on assistant response + `eos_id=3`).
- Fine-tuned **`EXP07`** directly from **`EXP05` `best.pt`** (`e3acf458...`, never reinitialized):
  - `120` steps, `12` CC0-1.0 Q&A/chat examples, `6.015s` CPU, `final_sft_loss: 1.167835`
  - `EXP07` `best.pt` SHA-256: `5773afe0ec488115e3039013dd620de4c90f39b07c7e3d492aef4c3d9abf6422`

## 2. Actual Inference Outputs (`temperature=0.0`, `eos_id=3`)
- All **5/5** prompts terminated cleanly at **`eos_id=3` (`eos_stopped: true`)** — first custom model to learn real end-of-response stopping!
- **Honest limitation:** On only `12` examples, `EXP07` mode-collapsed to `"The sky is blue."` across all 5 prompts. It is **not** ready for CONVERSE.

## 3. Preservation
- `EXP01`–`EXP05`, Tokenizer v2, and official Tokenizer v3 remain completely untouched.
