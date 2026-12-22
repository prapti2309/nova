# N.O.V.A. — Phase 10.6.14 Tokenizer v3 Research

- **Recommended algorithm:** **SentencePiece BPE** with `byte_fallback=True` (eliminates `<unk>` completely on any UTF-8 character, punctuation, or code symbol).
- **Measured `NovaTransformer` parameter & memory impact (`dim=96, n_layers=3, n_heads=3, max_seq_len=64`):**

| `vocab_size` | Total Params (Untied) | `tok_emb` / `lm_head` each | FP32 Weight Size | Total Params (Tied) |
| ---: | ---: | ---: | ---: | ---: |
| `512` *(current)* | `430,752` | `49,152` | `1.64 MB` | `381,600` |
| **`2,048`** *(recommended)* | **`725,664`** | `196,608` | **`2.77 MB`** | **`529,056`** |
| `4,096` | `1,118,880` | `393,216` | `4.27 MB` | `725,664` |

**Recommendation:** Use **`vocab_size = 2,048`** with `byte_fallback=True` — modest `+1.13 MB` fp32 growth, zero `<unk>` tokens, dramatically lower fragmentation on prose/chat/code.
