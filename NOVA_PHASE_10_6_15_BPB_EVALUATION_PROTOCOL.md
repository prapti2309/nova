# N.O.V.A. — Phase 10.6.15 Bits-Per-Byte (BPB) Evaluation Protocol

Raw perplexity is **not comparable** across different vocabulary sizes (`512` vs `2,048`). Every comparison between `EXP04` and `EXP05` must use **bits-per-byte (BPB)** on identical raw UTF-8 text:

$$\text{BPB} = \frac{\sum \text{NLL}_{\text{nats}}}{N_{\text{raw UTF-8 bytes}} \cdot \ln(2)}$$

- **Text source:** Identical `corpus_v3/val.txt` and `corpus_v3/test.txt` raw files (unchanged normalization).
- **Byte count:** `len(raw_text.encode("utf-8"))` computed over the exact evaluated split text.
- **Masking:** `pad_id=0` ignored (`reduction="sum"` for total NLL).
- **Byte-fallback tokens:** Included directly in NLL sum (no special dropping or skipping).
- **EOS/special tokens:** Excluded from byte denominator; included only if emitted in the evaluated sequence.
- **Aggregation:** Sum NLL across all evaluated sequences divided by total raw UTF-8 bytes × `ln(2)`.
