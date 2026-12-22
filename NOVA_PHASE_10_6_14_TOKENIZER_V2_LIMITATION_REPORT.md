# N.O.V.A. — Phase 10.6.14 Tokenizer v2 Limitation Report

- **Tokenizer v2:** SentencePiece BPE, `vocab_size=512`, `SHA-256: 64863f13...` (trained on 20 technical sentences).
- **Measured fragmentation across domains:**

| Domain | Words | Tokens | Tokens/Word | `<unk>` Count |
| --- | ---: | ---: | ---: | ---: |
| `literary` | `15` | `37` | `2.47` | `0` |
| `technical` | `9` | `18` | `2.00` | `0` |
| `chat` (`Hello! ... ?`) | `10` | `29` | **`2.90`** | **`2`** |
| `code` (`def add(a, b): ... #`) | `11` | `30` | **`2.73`** | **`4`** |

**Diagnosis:** Tokenizer v2 fragments everyday chat/code heavily (`2.7–2.9 tok/word`) and produces `<unk>` on common punctuation (`!`, `?`, `:`, `;`, `(`, `)`, `#`). Meanwhile, word-order incoherence and repetition are caused by model scale (`430K` params) and short context (`max_seq_len=64`).
