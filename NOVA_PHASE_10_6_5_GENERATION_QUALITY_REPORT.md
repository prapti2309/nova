# N.O.V.A. — Phase 10.6.5 Generation Quality Report

**Settings:** `max_new_tokens=16`, `temperature=0.8`, `top_k=20`, `seed=42`, CPU-only, **Tokenizer v2**.

| Category | Prompt | `EXP02` Output | `EXP03` Output |
| --- | --- | --- | --- |
| Sentence completion | `Language models predict` | `etectction step, disk sutsjeed a SiLUteval feed-forw` | `etect uns. Et reest. ur` |
| Basic conversation | `Hello, how are you?` | `ul BPEev reques hidlpsxpuilds e RMSN VV. ov texterges` | `ing safeldaes are ser bings` |
| Explanation | `Explain why validation loss matters:` | `ul BPEev reques hidlpsxpuildsenetweQLforevalmor-forw` | `ing safiistsamteest. ur` |
| Arithmetic | `2 + 3 =` | `ul BPEev reques hid iseneruilds sizeable s sub posientb e` | `ing safeldamteest. ur` |
| Java code | `public boolean isEven(int n) {` | `ultracting fotarydictPiecodeS At VV. ov textctly` | `ing safeldamteest. ur` |
| Python code | `def add(a, b):` | `xation must beus model stepeneruilds a SiLUtevalM texterges` | `. uns. ues are ser ur` |
| Summarisation | `Summarize: Checkpoints save model weights.` | `Vmbparaxpq byte CMotri autI whenatesmoralu` | `Tess. urt reest. ur` |
| Repetition | `The The The` | `tionompu embeddingocuus modelinearattenR a SiLUtessientb e` | `. uns models the. Aes. ur` |

## Honest Assessment
- Neither `EXP02` nor `EXP03` follows instructions, answers questions, computes arithmetic, or writes valid code.
- `EXP03` shows **stronger mode collapse** (`"ing safeldamteest. ur"` repeated across 4 prompts) than `EXP02`, confirming that lower perplexity on `~10K` tokens does **not** yield coherent generation.
- `generate()` has no EOS stop condition; all prompts ran to the full `16`-token limit (`0.09–0.72s` CPU latency).
