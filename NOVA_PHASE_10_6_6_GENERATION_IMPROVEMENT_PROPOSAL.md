# N.O.V.A. — Phase 10.6.6 Generation Improvement Proposal

**Date:** 2026-12-22  
**Status:** Proposal only — **`apps/inference/app/model.py` has not been modified.**

## 1. Current `NovaTransformer.generate()` Gaps
- No `eos_id` stopping condition (always runs to `max_new_tokens`).
- No repetition penalty (contributed to `EXP03`'s repeated `"ing safeldamteest. ur"` suffix).
- Already supports `temperature`, `top_k`, `top_p`, and fixed `seed` for reproducibility.

## 2. Proposed Minimal Backwards-Compatible Change
Add two optional keyword arguments to `generate()` with defaults that preserve 100% existing behaviour:
- `eos_id: int | None = None` — stop decoding immediately when `int(next_tok.item()) == eos_id`.
- `repetition_penalty: float = 1.0` — divide positive / multiply negative logits of previously seen tokens when `> 1.0`.

## 3. Compatibility & Testing
- Zero weight/checkpoint format changes (`EXP01`, `EXP02`, `EXP03` remain 100% compatible).
- Add unit tests verifying early EOS stop, penalty suppression of immediate token loops, and identical output when defaults (`eos_id=None, repetition_penalty=1.0`) are used.
