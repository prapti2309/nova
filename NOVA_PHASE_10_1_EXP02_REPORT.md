# N.O.V.A. — Phase 10.1 Report: `EXP02` & Tokenizer v2

**Date:** 2026-12-22  
**Approved Strategy:** Option B (Hybrid), CPU-first local development.  
**Safety Confirmation:** `EXP01` was not modified, overwritten, or retrained. No external downloads or user/private data were used.

---

## 1. Configuration & Provenance

- **Experiment ID:** `exp02` (`apps/inference/experiments/exp02/`)
- **Architecture:** `NovaTransformer` (`vocab_size=512`, `dim=96`, `n_layers=3`, `n_heads=3`, `n_kv_heads=3`, `max_seq_len=64`)
- **Total Parameters:** `430,752`
- **Dataset:** `nova-exp02-original-cc0` (`CC0-1.0`, locally authored technical prose, `contains_user_data: false`)
  - Train split: `160` lines, `13,312` bytes, SHA-256 `cc3450e099eb71289db663cfda0290322ff1f0763952bfed6ad58c5c11922137`
  - Held-out eval split: `32` lines, `2,780` bytes, SHA-256 `76be17a06c2c16efa5ca54a58f67d0d8959eb49721dea0bc6a192e71113aabdf`
- **Tokenizer v2 (SentencePiece BPE, `vocab_size=512`, `459` merges):**
  - SHA-256: `64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`
- **Best Checkpoint (`best.pt`):**
  - SHA-256: `6048534815942b6f7291b3d13de0787953e93ef4e465df9fd8569061f99a0566`
- **Experiment Report SHA-256:** `221b77b25d216fb67f65bba56c868f6790491ad2e4452ad93a40fca7f561a21e`

---

## 2. Training & Held-Out Evaluation Metrics

| Metric | Value |
| --- | --- |
| **Final Step** | `40` |
| **Tokens Processed** | `2,480` |
| **Elapsed Time (CPU)** | `3.531s` |
| **Train Loss** | `5.228688` |
| **Held-out Eval Loss** | `6.284345` |
| **Perplexity** | `536.113` |
| **Top-1 / Top-5 Accuracy** | `0.022071` / `0.04584` (`1,178` eval tokens) |
| **Eval Throughput** | `5,802.96 tok/s` (`0.203s`) |

*(Note: `EXP02` uses a `512`-token vocabulary vs. `EXP01`'s smaller vocabulary, so raw cross-entropy loss and perplexity are **not directly comparable** between `EXP01` and `EXP02`.)*

---

## 3. Sample Generation (Honest Qualitative Assessment)

- **Prompt:** `"Language models predict"`
- **Output (`max_new_tokens=16`, `temp=0.8`, `top_k=20`, `seed=42`):** `"etectction step, disk sutsjeed a SiLUteval feed-forw"`
- **Assessment:** Expected for a `430K`-param model trained for `40` steps on `2,480` tokens. Proves end-to-end scaling of vocabulary (`512`) and model size (`430,752` params) on CPU without memory issues, **not** conversational fluency.

---

## 4. Next Recommended Step (Phase 10.2 — Pending Approval)

- For the **custom track**, train on a much larger licensed corpus with longer steps only if desired for research.
- For the **hybrid conversational track** (Option B), evaluate a compact, permissively licensed open-weight pretrained model in an explicitly isolated inference adapter before any CONVERSE integration.
