# N.O.V.A. — Phase 10.6.18 `EXP05` Final Evaluation

| Split | Raw UTF-8 Bytes | Eval Tokens | Total NLL (nats) | **BPB** | Loss (per tok)* | PPL (per tok)* | Top-1 | Top-5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Full `val`** | `61,270` | `19,499` | `109,316.14` | **`2.574014`** | `5.606243` | `272.1200` | `9.73%` | `22.23%` |
| **Full `test`** | `111,663` | `36,983` | `215,473.00` | **`2.783929`** | `5.826272` | `339.0921` | `7.80%` | `20.41%` |

*(Raw per-token loss and perplexity are **not directly comparable** to `EXP04` due to different vocabulary sizes: `2,048` vs. `512`.)*

## Fixed-Prompt Generation Samples (`eos_id=3, repetition_penalty=1.2`, ZERO `<unk>`)
- `"Alice was beginning to get"` → `"her very the little door, and, if you had been it was a rored I. She went on the"`
- `"The art of war is"` → `"not a little little door, and, if you had been it was a ro-but. She went on the"`
- `"Hello, how are you?"` → `"In a little little door, and, if you had been it was a rly. I am a large and she"`
- `"Language models predict"` → `". \"I have been da, if you had been it was a ro and I am a large and they"`
