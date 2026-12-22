# N.O.V.A. — Phase 10.6.7 `EXP04` Final Execution Plan

**Status:** **Ready for your approval to launch `EXP04` training.** Stopped cleanly before execution.

- **Experiment ID:** `exp04` (`apps/inference/experiments/exp04/`)
- **Architecture:** Unchanged `NovaTransformer` (`430,752` params, `vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `max_seq_len=64`)
- **Tokenizer:** `EXP02` **Tokenizer v2** (`64863f13...`) — ~`5.4%` `<unk>` rate on Gutenberg #11 documented transparently
- **Dataset:** `nova-exp04-pg11-alice-pd` (`71,482` train / `4,371` val / `5,282` test tokens)
- **Training:** `max_steps=800`, `grad_accum_steps=4`, `seq_len=32` (`~102,400` tokens processed, ~1.43 epochs), `lr=1e-3`, `val_interval=100`, `seed=42`, CPU-only
- **Resource estimate:** `< 150 MB` RAM, `< 10 MB` disk, ~`2–5` minutes CPU runtime.
