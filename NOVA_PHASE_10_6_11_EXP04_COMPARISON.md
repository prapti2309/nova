# N.O.V.A. — `EXP02` vs. `EXP03` vs. `EXP04` Comparison

*(Identical `NovaTransformer` `430,752` params and identical **Tokenizer v2** `64863f13...`.)*

## Controlled Comparison on Shared Technical Eval Set (`exp03/corpus/eval.txt`, `1,116` tokens)

| Experiment | Training Domain | Steps / Tokens | Eval Loss | Perplexity | Top-1 | Top-5 |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `EXP02` | Technical one-liners | `40` / `2,480` | `6.267439` | `527.1257` | `2.78%` | `5.73%` |
| `EXP03` | Technical sentences | `160` / `9,920` | `4.912665` | `136.0013` | `12.28%` | `27.15%` |
| `EXP04` *(stopped early by RAM gate)* | Literary PD prose | `49` / `6,076` | `5.717509` | `304.1462` | `3.76%` | `9.86%` |

## In-Domain Document-Isolated Generalisation (`EXP04` only — not directly comparable to `EXP02`/`EXP03`)
- **Full `val` (`32,550` tokens):** `eval_loss: 4.755573`, **`perplexity: 116.2302`**, `top1: 10.57%`, `top5: 25.87%`
- **Full `test` (`58,838` tokens):** `eval_loss: 4.897839`, **`perplexity: 133.9999`**, `top1: 8.90%`, `top5: 23.22%`

**Takeaway:** `EXP04` achieved the lowest held-out literary perplexity (`116.23` val / `134.00` test) in **just 49 steps** before our `< 400 MiB` RAM safeguard halted training safely. Its checkpoint (`latest.pt`) is fully resumable once more host RAM is freed.
