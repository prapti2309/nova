# N.O.V.A. — Phase 10.6.16 Tokenizer v3 Implementation Report

**Decision: `PASS — READY FOR EXP05`.**

- **File modified:** `apps/inference/training/tokenizer.py` (added optional `byte_fallback: bool = False` to `TokenizerConfig` and passed `byte_fallback=cfg.byte_fallback` to `spm.SentencePieceTrainer.train`).
- **Temporary feasibility test (`exit code 0`):** `vocab_size=2048`, `byte_fallback=True`, `1,701` BPE merge steps on `corpus_v3/train.txt` (temp dir only; not saved as official Tokenizer v3).

| Probe | Tokens | `<unk>` Count | Lossless Round-Trip |
| --- | ---: | ---: | --- |
| `english` | `10` | **`0`** | **`true`** |
| `unicode_punct` (`—`, `“`, `”`, `’`, `?`, `!`) | `24` | **`0`** | **`true`** |
| `emoji` (`😀🚀`) | `15` | **`0`** | **`true`** |
| `code` (`def add(a, b): ... # {x: [1, 2]}`) | `25` | **`0`** | **`true`** |
