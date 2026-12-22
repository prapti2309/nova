# N.O.V.A. — Phase 10.6.7 Dataset Validation Report

**Manifest:** `NOVA_PHASE_10_6_7_DATASET_MANIFEST.json`  
**Source:** Project Gutenberg #11 (*Alice's Adventures in Wonderland*, Lewis Carroll) — Public Domain  
**Raw SHA-256:** `01b38ea4c710a84bc18d0bd41271a5a1a92b94e97b2812f4dece97d4a694725e` (`174,311` bytes)  
**Unique paragraphs:** `800` (`17` duplicates/short fragments removed)

| Split | Paragraphs | Bytes | Tokens (Tok v2) | `<unk>` Tokens | `<unk>` Rate | SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `train` (85%) | `680` | `133,450` | `71,482` | `3,820` | `5.34%` | `ef56bacd...` |
| `val` (7.5%) | `60` | `8,383` | `4,371` | `265` | `6.06%` | `411f6c58...` |
| `test` (7.5%) | `60` | `9,947` | `5,282` | `319` | `6.04%` | `6c2ef726...` |
| **Total** | **`800`** | **`151,780`** | **`81,135`** | **`4,404`** | **`5.43%`** | — |

**Honest Finding:** `<unk>` rate (`~5.4%`) is elevated because Tokenizer v2 (`64863f13...`) was trained on a small technical corpus lacking literary characters/punctuation. Reusing Tokenizer v2 keeps `EXP04` directly comparable to `EXP02`/`EXP03`; training Tokenizer v3 on literary text should be evaluated in `EXP05`.
