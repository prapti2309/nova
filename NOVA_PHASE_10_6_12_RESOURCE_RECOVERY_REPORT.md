# N.O.V.A. — Phase 10.6.12 Resource Recovery Report

- **Fresh available RAM:** **`1,233.3 MiB`** (`84%` load of `7.92 GiB` total) — **well above** the `400 MiB` safety stop.
- **Why RAM fell previously:** Host started at `697.5 MiB` free before `EXP04` launched, so transient Python/PyTorch/OS pressure briefly crossed `< 400 MiB` and triggered `cancel_check` safely.
- **Checkpoint size:** `5.0 MiB` per file (`~10 MiB` total for `best.pt` + `latest.pt`).
- **Estimated remaining runtime (`751` steps):** `~183s` (~3 minutes) at the observed `~0.244s/step` CPU rate.
