# N.O.V.A. — Final Comparison: `EXP02` vs. `EXP03` vs. `EXP04`

*(All use identical `NovaTransformer` `430,752` params and identical **Tokenizer v2** `64863f13...`.)*

## `EXP04` Progress Across Resume (`step 49 → step 800`, Document-Isolated `corpus_v3`)

| Split | Step 49 Loss / PPL | Step 800 Loss / PPL | Top-1 (49 → 800) | Top-5 (49 → 800) |
| --- | --- | --- | --- | --- |
| **Full `val`** (`32,550` tok) | `4.756` / `116.23` | **`3.636` / `37.92`** | `10.57% → 19.62%` | `25.87% → 45.16%` |
| **Full `test`** (`58,838` tok) | `4.898` / `134.00` | **`3.788` / `44.18`** | `8.90% → 17.42%` | `23.22% → 42.35%` |

## Shared Technical Eval Set (`exp03/corpus/eval.txt`, `1,116` tokens)

| Experiment | Training Domain | Steps | Eval Loss | Perplexity | Top-1 | Top-5 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `EXP02` | Technical one-liners | `40` | `6.267439` | `527.1257` | `2.78%` | `5.73%` |
| `EXP03` | Technical sentences | `160` | `4.912665` | `136.0013` | `12.28%` | `27.15%` |
| `EXP04` *(out-of-domain)* | Literary PD prose | `800` | `5.127161` | `168.5380` | `6.18%` | `24.64%` |
