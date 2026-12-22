# N.O.V.A. — Phase 10.10 Final Readiness Report
## `NOVA_PRETRAIN_CORPUS_V1` (`3,160,310` Tokens, `0` `<unk>`)

**Date:** 2026-12-22  
**Decision: `READY`** — `NOVA_PRETRAIN_CORPUS_V1` is built, tokenized, checksummed, and ready for `EXP12`. **No model training was launched.**

---

## 1. Corpus Summary (`apps/inference/experiments/pretrain_corpus_v1/`)

| Split | Bytes | Tokens (Tok v3) | `<unk>` Tokens | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| **`train` (~90%)** | `7,549,998` | **`2,838,943`** | **`0`** | `3712ce0fe1b6b302bf1041c8589c0fd492b787779a24040f89c30ca4c57ac231` |
| **`val` (~5%)** | `397,157` | **`151,913`** | **`0`** | `7ac479aafbd73182fec14d24071501ca587b6e6802004036ea739217f6e12ea6` |
| **`test` (~5%)** | `457,968` | **`169,454`** | **`0`** | `9c4aa2a87e48a618b9f5c4e71aa6e1ee4f7864932b048f54069ee3b5ebc10202` |
| **Total** | **`8,405,123`** | **`3,160,310`** | **`0`** | — |

- **Sources & Licences:**
  1. **7 full Project Gutenberg works** (`Public Domain`): `5` train (`pg11_alice`, `pg132_artofwar`, `pg16_peterpan`, `pg21_aesop`, `pg2814_dubliners`), `1` val (`pg1952_wallpaper`), `1` test (`pg43_jekyll`).
  2. **`databricks/databricks-dolly-15k`** (`CC BY-SA 3.0`, `15,011` records, raw SHA-256 `2df90833...`), deterministic `90% / 5% / 5%` split.
- **Tokenizer v3 SHA-256:** `77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a` (`vocab=2,048`, `byte_fallback=True`)
- **Build time:** `9.34s` (`exit code 0`).
- **Preservation:** `EXP01`–`EXP11`, Tokenizer v2, and Tokenizer v3 remain completely untouched.

## 2. Proposed `EXP12` (Awaiting Approval)
- **Model:** `NovaTransformer` (`vocab=2,048`, `dim=128`, `n_layers=4`, `n_heads=4`, `max_seq_len=128` — `~1.3M` params)
- **Corpus:** `NOVA_PRETRAIN_CORPUS_V1` (`2.84M` train tokens, `151.9K` val, `169.5K` test)
- **Hardware note:** Full multi-epoch pretraining on `2.84M` tokens is slow on 4-core Windows CPU; a short smoke run works locally, while full pretraining is better suited to MacBook Air M2 (16 GB) or GPU.

**Stopped cleanly here awaiting your explicit approval.**
