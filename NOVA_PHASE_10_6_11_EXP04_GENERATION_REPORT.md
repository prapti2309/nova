# N.O.V.A. — Phase 10.6.11 `EXP04` Generation Report

**Checkpoint:** `exp04/checkpoints/best.pt` (`global_step: 49`, `d157ad01...`)  
**Settings:** `max_new_tokens=24`, `temperature=0.8`, `top_k=20`, `seed=42`.

| Prompt | Default Output | `eos_id=3, repetition_penalty=1.2` |
| --- | --- | --- |
| `Alice was beginning to get` | `her ⁇ , ⁇ I ⁇ a sheer was she,e wou she n` | `h she, ⁇ eow a sheer was she,e wou she n` |
| `The art of war is` | `ing she, ⁇ I ⁇ a sheer was she,e wou she n` | `ing she, ⁇ theow a sheere g she,e wou she n` |
| `Hello, how are you?` | `⁇ she, ⁇ I ⁇ a sheer was she,e wou she n` | `ing she, ⁇ the g h a sheer wass the,e wou she n` |
| `Language models predict` | `se she fell fhe a sheer was she,e wou she n` | `se she fel to g h a sheer was she,e wou she n` |

**Honest Assessment:** After only `49` steps (`6,076` tokens), `EXP04` produces literary word fragments (`"she fell"`, `"a sheer was she"`) with visible `<unk>` (`⁇`) symbols from Tokenizer v2 and repetitive suffix loops — **not** conversational fluency.
