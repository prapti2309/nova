# N.O.V.A. — Phase 10.6.9 Final Dataset Integrity Gate Report

**Date:** 2026-12-22  
**Gate Verdict:** **STOPPED — Check 1 (Document-Level Split Isolation) FAILED.** `EXP04` training was **not** started.

---

## 1. Gate Checklist

| # | Check | Result | Evidence |
| --- | --- | --- | --- |
| 1 | **Document-level split isolation** | **FAIL** | `build_exp04_corpus_v2.py` concatenated 120 paragraphs from each of 5 files and sliced `[0:510]` / `[510:555]` / `[555:600]`. `pg21_aesop.txt` appears in **all three splits** (`30` train / `45` val / `45` test). `val` and `test` contain **only** Aesop's Fables (style bias). |
| 2 | **Exact paragraph overlap** | **PASS** | `train ∩ val = 0`, `train ∩ test = 0`, `val ∩ test = 0` |
| 3 | **Text normalisation audit** | **PASS** | Only typography replaced (`“ ” → "`, `‘ ’ → '`, `—/– → -`, `_ → ""`); all words preserved; raw files untouched |
| 4 | **Provenance & raw SHA-256** | **PASS** | 5 Project Gutenberg public-domain works recorded with raw SHA-256 in `NOVA_PHASE_10_6_8_REVISED_DATASET_MANIFEST.json` |
| 5 | **Tokenizer v2 validation** | **PASS** | SHA-256 `64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`, `vocab_size = 512`, no retraining |
| 6 | **Fresh RAM & disk check** | **PASS** | `1.01 GiB` available RAM, `15.50 GiB` free disk (sufficient for `430K`-param CPU run `< 150 MB` RSS) |

---

## 2. Required Correction Before Launching `EXP04`

To achieve true **document-level isolation** with balanced genres:
- **Option A (fastest, 0 extra downloads):** Assign whole documents cleanly — e.g. `pg11_alice` + `pg132_artofwar` + `pg16_peterpan` → `train` (360 paras), `pg1952_wallpaper` → `val` (120 paras), `pg21_aesop` → `test` (120 paras). **Zero source-document leakage** across splits.
- **Option B:** Add 1–2 more independent public-domain sources so `val` and `test` each contain multiple writing styles.

**`EXP04` remains gated until you approve the corrected split.**
