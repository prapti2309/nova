# N.O.V.A. — Phase 10.6.17 `EXP05` Integrity Report

- **`EXP01`–`EXP04` & Tokenizer v2:** Untouched.
- **Tokenizer v3 SHA-256:** `77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a` (`vocab_size=2,048`, `byte_fallback=True`).
- **`EXP05` `best.pt` / `latest.pt`:** Saved atomically at step `618` (`cancelled: true` due to `< 400 MiB` RAM safeguard); fully resumable to step `800`.
- **No NaN/Inf losses** observed across training or full split evaluations.
