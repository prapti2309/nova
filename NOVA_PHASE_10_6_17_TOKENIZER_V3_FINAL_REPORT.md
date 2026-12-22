# N.O.V.A. — Phase 10.6.17 Official Tokenizer v3 Final Report

- **Path:** `apps/inference/experiments/exp05/tokenizer/tok.model`
- **Algorithm:** SentencePiece BPE, `vocab_size = 2,048`, `byte_fallback = True`, `pad=0, unk=1, bos=2, eos=3`
- **SHA-256:** `77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a`

| Domain | `v2` Tok/Word (`<unk>`) | `v3` Tok/Word (`<unk>`) | `v3` Round-Trip |
| --- | ---: | ---: | --- |
| `literary` | `2.47` (`0`) | **`1.47`** (`0`) | **`true`** |
| `technical` | `2.00` (`0`) | `3.00` (`0`) | **`true`** |
| `chat` | `2.90` (`2`) | **`2.20`** (`0`) | **`true`** |
| `code` | `2.73` (`4`) | **`2.00`** (`0`) | **`true`** |
