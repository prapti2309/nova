# N.O.V.A. — Phase 10.6.8 Tokenizer v2 Coverage Report

- **Tokenizer:** `EXP02` **Tokenizer v2** (unchanged, `SHA-256: 64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d`)
- **Top missing chars in v1 (`pg11_alice.txt`):** `“`, `”`, `’`, `!`, `_`, `—`, `:`, `?`, `W`, `;`, `O`, `Y`, `(`, `)`, `‘`, `K`, `X`, `J`
- **Justification:** Normalized curly quotes, em/en-dashes, and Gutenberg `_italic_` markers to standard ASCII without altering words.

| Stage | Tokens | `<unk>` Tokens | `<unk>` Rate |
| --- | ---: | ---: | ---: |
| `corpus` v1 (PG #11 only) | `81,135` | `4,404` | `5.43%` |
| `corpus_v2` (5 sources, raw) | `123,857` | `4,098` | `3.31%` |
| `corpus_v2` (5 sources, normalized) | **`123,439`** | **`3,669`** | **`2.97%`** *(test split: `1.81%`)* |

**Honest Limitation:** Reaching `< 2.0%` overall with Tokenizer v2 is blocked by standard ASCII punctuation/capitals (`!`, `:`, `?`, `;`, `W`, `O`, `Y`, `K`, `X`, `J`) absent from Tokenizer v2's original 20-sentence training corpus. We keep Tokenizer v2 for `EXP04` to maintain direct comparability with `EXP02` & `EXP03`; a broader Tokenizer v3 is recommended for `EXP05`.
