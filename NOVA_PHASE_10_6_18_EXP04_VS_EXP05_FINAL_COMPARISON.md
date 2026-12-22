# N.O.V.A. — Final Equal-Step Comparison: `EXP04` vs. `EXP05` (Step 800 vs. Step 800)

| Metric (Same Raw UTF-8 Text) | `EXP04` (Tok v2, step 800) | `EXP05` (Tok v3, step 800) | Delta |
| --- | ---: | ---: | --- |
| **Full `val` BPB** (`61,270` B) | `2.786446` | **`2.574014`** | **`-0.212432` bpb (better)** |
| **Full `test` BPB** (`111,663` B) | `2.879892` | **`2.783929`** | **`-0.095963` bpb (better)** |
| **Full `val` NLL (nats)** | `118,337.92` | **`109,316.14`** | **`-9,021.79` nats** |
| **Full `test` NLL (nats)** | `222,900.48` | **`215,473.00`** | **`-7,427.48` nats** |
| **`<unk>` (`⁇`) in samples** | Multiple per sample | **`0` in all 4 samples** | **100% eliminated** |

*(Interim step-618 `EXP05` BPB was `2.605289` val / `2.793219` test; step-800 improved both further.)*
