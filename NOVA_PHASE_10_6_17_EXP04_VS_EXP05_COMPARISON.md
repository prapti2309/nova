# N.O.V.A. — `EXP04` vs. `EXP05` Bits-Per-Byte (BPB) Comparison

*(Evaluated on identical raw UTF-8 text: `corpus_v3/val.txt` `61,270` bytes and `corpus_v3/test.txt` `111,663` bytes.)*

| Metric (Lower BPB is Better) | `EXP04` (Tok v2, step 800) | `EXP05` (Tok v3, step 618) | Delta |
| --- | ---: | ---: | --- |
| **Full `val` BPB** | `2.786446` | **`2.605289`** | **`-0.181157` bpb** |
| **Full `test` BPB** | `2.879892` | **`2.793219`** | **`-0.086673` bpb** |

## Generation Samples (`EXP05`, `eos_id=3, repetition_penalty=1.2`, ZERO `<unk>` tokens)
- `"Alice was beginning to get"` → `"that they were not a ro, with the cro-pao had been that the same. Sheer-ma"`
- `"Hello, how are you?"` → `"In a work. The author was a time of these that it in his namely and the other. She went on"`

**Conclusion:** Tokenizer v3 (`vocab=2,048, byte_fallback=True`) **beat `EXP04` on both validation and test BPB** in only `618` steps and completely eliminated `<unk>` (`⁇`) artefacts.
