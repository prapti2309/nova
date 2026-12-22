# N.O.V.A. — Phase 10.6.16 Compatibility Report

- **Tokenizer v2 SHA-256:** `64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d` (`vocab_size: 512`, loads identically).
- **`EXP04` `best.pt`:** Loads identically (`global_step: 800`).
- **`NovaTransformer` at `vocab_size=2048`:** Instantiates cleanly (`725,664` untied parameters).
- **Default `byte_fallback=False`:** Preserves 100% existing behavior for all callers.
