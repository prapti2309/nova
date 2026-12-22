# N.O.V.A. — Phase 10.6.17 `EXP05` Training Report

**Decision: `CONDITIONAL PASS`** — Training paused safely at **step `618` / `800`** by the `< 400 MiB` RAM safeguard (`ram_before: 807.9 MiB → ram_after: 356.9 MiB`). Atomic recoverable checkpoints saved (`best.pt` and `latest.pt`).

- **Architecture:** `NovaTransformer` (`vocab=2,048`, `dim=96`, `n_layers=3`, `n_heads=3`, `max_seq_len=64`, **`725,664` params**)
- **Steps / Tokens / Time:** `618` / `800`, `76,632` tokens, `115.719s` CPU
- **`best.pt` SHA-256:** `f881d56cf877f2603d9609aac8f2f47a24448a0baccd4846d0870e8b1e414a2f`
- **`latest.pt` SHA-256:** `5415cfe9e0da40b38c595928171127173114015837c9075ec03fb174bccda3c0`
- **Full `val` (`19,499` tok):** `eval_loss: 5.674361`, `perplexity: 291.3022`, `top1: 9.25%`, `top5: 21.58%`
- **Full `test` (`36,983` tok):** `eval_loss: 5.845715`, `perplexity: 345.7497`, `top1: 8.41%`, `top5: 20.22%`
*(Raw perplexity is **not directly comparable** to `EXP04` due to different vocabulary sizes; see BPB comparison.)*
