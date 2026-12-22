# N.O.V.A. — Phase 10.6.6 Dataset Engineering Report

**Date:** 2026-12-22  
**Status:** Design only — **no external datasets downloaded, no existing files modified.**

---

## 1. Verified `EXP02` vs. `EXP03` Audit Confirmation
- Shared evaluation set (`exp03/corpus/eval.txt`, `1,116` tokens) was strictly unseen by both `EXP02` and `EXP03`.
- Identical `NovaTransformer` (`430,752` params) and identical **Tokenizer v2** (`64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`).
- Identical `evaluate_checkpoint()` masking (`ignore_index=0`), perplexity (`exp(mean_loss)`), and top-1/top-5 implementation.

## 2. Proposed `EXP04` Corpus Specification
- **Initial target:** `100,000–150,000` tokens (expandable toward `500K` only after benchmarking runtime).
- **Format:** Coherent multi-sentence paragraphs (explanatory prose, everyday dialogue, concise Q&A) — replacing isolated single sentences.
- **Provenance / Licence:** Public-domain / CC0-1.0 only (e.g. Project Gutenberg public-domain works or verified CC0 text); zero user/private data.
- **Splits:** Deterministic `85%` train / `7.5%` val / `7.5%` locked held-out test, deduplicated by normalized hash before splitting.
- **Tokenizer decision:** Keep **Tokenizer v2** (`vocab_size=512`) for `EXP04` so loss/perplexity stay directly comparable to `EXP02` and `EXP03`; measure `<unk>` rate on the new corpus before deciding on a Tokenizer v3 in `EXP05`.

## 3. Quality Metrics to Record at Build Time
Unique sentences, unique paragraphs, total tokens, vocabulary coverage, sentence/paragraph length distributions, duplicate rate, train/val/test overlap (`0` required), `<unk>` token rate, and SHA-256 manifest.
