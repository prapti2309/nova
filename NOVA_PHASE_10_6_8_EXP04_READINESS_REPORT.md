# N.O.V.A. — Phase 10.6.8 `EXP04` Readiness Report

**Status:** **Ready for `EXP04` training authorisation.** Stopped cleanly before training.

- **Corpus:** `apps/inference/experiments/exp04/corpus_v2/` (`5` public-domain sources, `600` unique paragraphs, **`123,439` tokens**, `2.97%` `<unk>` overall / `1.81%` test)
- **Model:** Unchanged `NovaTransformer` (`430,752` params, `vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `max_seq_len=64`)
- **Tokenizer:** `EXP02` **Tokenizer v2** (`64863f13...`) — directly comparable to `EXP02` & `EXP03`
- **Training Config:** `max_steps=800`, `grad_accum_steps=4`, `seq_len=32`, `lr=1e-3`, `val_interval=100`, `seed=42`, CPU-only (`< 150 MB` RAM, ~2–5 min estimated)

**Awaiting your explicit go-ahead to launch `EXP04` training.**
