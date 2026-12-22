# N.O.V.A. — Phase 10.6.5 Evaluation Integrity Report

**Date:** 2026-12-22  
**Safety Confirmation:** Read-only audit. `EXP01`, `EXP02`, `EXP03`, Tokenizer v2, and all artefacts are untouched.

---

## 1. Controlled Apples-to-Apples Re-Evaluation (`exp03/corpus/eval.txt`, `1,116` tokens)

Both checkpoints use the identical `NovaTransformer` (`430,752` params) and identical **Tokenizer v2** (`SHA-256: 64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`).

| Metric | `EXP02` (`best.pt`, step 40) | `EXP03` (`best.pt`, step 160) | Delta |
| --- | --- | --- | --- |
| **Eval loss** | `6.267439` | **`4.912665`** | `-1.354774` |
| **Perplexity** | `527.1257` | **`136.0013`** | `-391.1244` (~3.88× lower) |
| **Top-1 accuracy** | `0.027778` (`2.78%`) | **`0.122760`** (`12.28%`) | `+4.42×` |
| **Top-5 accuracy** | `0.057348` (`5.73%`) | **`0.271505`** (`27.15%`) | `+4.73×` |

**Conclusion:** `EXP03`'s statistical improvement over `EXP02` is **independently verified** on an identical held-out token sequence.

---

## 2. `EXP03` Full Training History (`metrics.jsonl`)

| Step | Train Loss | Val Loss | Perplexity | LR | Overfit Warning |
| ---: | ---: | ---: | ---: | ---: | --- |
| `20` | `6.288567` | `6.148784` | `468.1478` | `9.87e-4` | `false` |
| `40` | `5.665210` | `5.693686` | `296.9862` | `9.01e-4` | `false` |
| `60` | `5.282495` | `5.259778` | `192.4389` | `7.47e-4` | `false` |
| `80` | `5.104677` | `5.129176` | `168.8779` | `5.52e-4` | `false` |
| `100` | `4.413515` | `4.997907` | `148.1029` | `3.47e-4` | **`true`** |
| `120` | `4.633832` | `4.931058` | `138.5260` | `1.69e-4` | `false` |
| `140` | `4.764275` | `4.914192` | `136.2092` | `4.64e-5` | `false` |
| `160` | `4.166917` | `4.912665` | `136.0013` | `1.07e-7` | **`true`** |

- Validation loss improved **monotonically** across all 8 intervals; `best.pt` corresponds to step `160` (final step).
- `overfitting_warning` triggered at steps `100` and `160` because `val_loss - train_loss` widened to `0.745748`.
