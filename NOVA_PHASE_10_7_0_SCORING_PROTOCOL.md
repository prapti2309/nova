# N.O.V.A. — Phase 10.7.0 Scoring Protocol

Keep **automatic measurements** strictly separate from **manual qualitative judgements**:

- **Automatic metrics:** `token_count`, `latency_s`, `termination_reason` (`eos` | `max_tokens`), `unk_count`, `bigram_repeat_ratio` (`1 - unique_bigrams / total_bigrams`).
- **Manual rubric (0–2 each, never inferred from perplexity):**
  - `relevance` (0 = unrelated, 1 = partial, 2 = on-topic)
  - `coherence` (0 = gibberish, 1 = word fragments, 2 = grammatical sentence)
  - `instruction_adherence` (0 = ignored, 1 = partial, 2 = followed)
  - `context_utilisation` (0 = missed fact, 1 = ambiguous, 2 = used prompt fact)
