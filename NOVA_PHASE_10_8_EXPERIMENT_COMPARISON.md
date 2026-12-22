# N.O.V.A. — Phase 10.8 Experiment Comparison (`EXP05` vs. `EXP06`)

| Experiment | `max_seq_len` / `seq_len` | Steps / Tokens | Time (CPU) | Full `val` BPB | Full `test` BPB | `best.pt` SHA-256 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| **`EXP05`** *(best baseline)* | `64` / `32` | `800` / `99,200` | `171.7s` | **`2.574014`** | **`2.783929`** | `e3acf458...` |
| `EXP06` | `128` / `64` | `400` / `50,400` | `41.2s` | `2.802245` | `2.995265` | `414e7a10...` |

**Model Selection:** **`EXP05` remains the best custom baseline**; `EXP06` was trained for half as many optimizer steps (`400` vs `800`) and did not beat `EXP05` on BPB.
