# N.O.V.A. — Phase 10.6.5 `EXP04` Proposal

**Status:** Proposal only — **stopped, awaiting approval.** No training or architecture changes performed.

## Evidence-Based Diagnosis
- `EXP03` proved our training pipeline learns statistically (perplexity `527 -> 136`, top-5 `5.7% -> 27.2%` on identical eval data), **but** `~10K` tokens of short single-sentence technical notes causes suffix mode collapse and cannot produce coherent language.
- Increasing steps on the same tiny corpus will worsen overfitting rather than fix fluency.

## Recommended `EXP04` Scope (Pending Approval)
1. **Data (primary lever):** Expand the CC0/public-domain corpus substantially (target `>= 100K–500K` tokens of **coherent multi-sentence prose**, not isolated one-liners) before increasing parameter count.
2. **Architecture (minimal, backwards-compatible):** Keep `dim=96, n_layers=3, n_heads=3` (`430K` params, `< 100 MB` RAM); optionally add an `eos_id` stop condition in `generate()` so outputs can terminate naturally.
3. **Evaluation:** Always score `EXP02`, `EXP03`, and `EXP04` on a **shared fixed held-out set** and evaluate repetition rate alongside perplexity.
