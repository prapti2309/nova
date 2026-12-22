# N.O.V.A. — Phase 10.6.16 Tokenizer Corpus Report

- **Source used for temporary feasibility:** `apps/inference/experiments/exp04/corpus_v3/train.txt` (`139,397` UTF-8 bytes, `360` unique paragraphs from 3 public-domain works; zero `val`/`test` leakage).
- **`corpus_v3` untouched:** No existing corpus files were modified.
- **Note:** With `byte_fallback=True`, SentencePiece guarantees `0` `<unk>` tokens on any UTF-8 character across prose, chat, Unicode punctuation, emoji, and code.
