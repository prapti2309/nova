# N.O.V.A. — Phase 10.6.13 `EXP04` Final Generation Report

**Checkpoint:** `exp04/checkpoints/best.pt` (`global_step: 800`, `3138281a...`)  
**Settings:** `max_new_tokens=24`, `temperature=0.8`, `top_k=20`, `seed=42`.

| Prompt | Default Output | `eos_id=3, repetition_penalty=1.2` |
| --- | --- | --- |
| `Alice was beginning to get` | `.  ⁇ I dishe fan aree.  ⁇ I she fe were of` | `.  ⁇ I dishe fan aree.  ⁇ I say wourp.` |
| `The art of war is` | `herself but the got aree.  ⁇ I she fe were of` | `herself but the got aree.  ⁇ I say wou shin` |
| `Hello, how are you?` | `s she feld of her sown ⁇ s the could now` | `.  ⁇ I dis wam a she dofiking the wour  ⁇ ` |
| `Language models predict` | `.  ⁇ II ⁇  I ⁇ ure she was say here of the n` | `.  ⁇ I dishe fan are saind ⁇  she here of the n` |

**Honest Assessment:** Despite a huge statistical drop in perplexity (`134.00 → 44.18` on unseen test books, `42.35%` top-5 accuracy), raw generation is still fragmented literary English with `<unk>` (`⁇`) artefacts from Tokenizer v2 and **not** conversational fluency. A broader tokenizer (eliminating `<unk>` typography gaps) + larger model/corpus is the clear scientific takeaway.
