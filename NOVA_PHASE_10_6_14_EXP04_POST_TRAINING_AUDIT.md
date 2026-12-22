# N.O.V.A. — Phase 10.6.14 `EXP04` Post-Training Audit

- **Final `best.pt` SHA-256:** `3138281a8e6e3fff12abd666df7f2dcb2a51221539c514cca00870e4d4b051b5` (`global_step: 800`)
- **Final `latest.pt` SHA-256:** `29ecbae422ac6e712dec7d6d59dcc5783ea26bf012e041d0b0daccac69e7a22c` (`global_step: 800`)
- **Best checkpoint occurred at:** step `800` (validation loss improved continuously from step `49`: `4.756 → 3.636`, perplexity `116.23 → 37.92`).
- **Held-out test (`58,838` tok):** `eval_loss: 3.788`, `perplexity: 44.18`, `top1: 17.42%`, `top5: 42.35%`.
- **Out-of-domain technical set (`1,116` tok):** `perplexity: 168.54` vs. in-domain test `44.18` (~3.8× gap, confirming domain sensitivity).
- **Generation quality:** Outputs remain fragmented with `<unk>` (`⁇`) artefacts — **not** conversational despite strong perplexity gains.
