# N.O.V.A. — `EXP02` vs. `EXP03` Controlled Comparison

**Direct Comparability:** **YES** — identical `NovaTransformer` (`430,752` params) and identical verified **Tokenizer v2** (`64863f13...`).  
*(Neither `EXP02` nor `EXP03` is directly comparable to `EXP01` due to different vocabulary size and architecture.)*

| Metric | `EXP02` | `EXP03` | Delta |
| --- | --- | --- | --- |
| **Unique train sentences** | `20` (repeated 8×) | `102` (unique) | `+82` |
| **Steps / Tokens** | `40` / `2,480` | `160` / `9,920` | `4×` |
| **Train loss** | `5.228688` | `4.166917` | `-1.061771` |
| **Held-out eval loss** | `6.284345` | `4.912665` | `-1.371680` |
| **Perplexity** | `536.113` | `136.0013` | `-400.1117` (~3.94× lower) |
| **Generalisation gap (`val - train`)** | `1.055657` | `0.745748` | `-0.309909` (improved) |
| **Top-1 accuracy** | `0.022071` | `0.12276` | `+0.100689` (~5.56×) |
| **Top-5 accuracy** | `0.04584` | `0.271505` | `+0.225665` (~5.92×) |
| **Elapsed time (CPU)** | `3.531s` | `15.438s` | `+11.907s` |
| **Conversational coherence** | Incoherent | Incoherent (repetitive suffixes) | Still non-conversational |

**Conclusion:** Diverse non-duplicated data + 4× steps substantially improved next-token prediction and generalisation gap on CPU (`~15.4s`). Conversational intelligence still requires orders of magnitude more data and compute (or a pretrained baseline on a host with more RAM / Apple Silicon).
