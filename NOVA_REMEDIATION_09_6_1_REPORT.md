# N.O.V.A. — Remediation 09.6.1 Report
## Experiment Management Regression & Integration Verification

**Date:** 2026-12-22  
**Safety Confirmation:** `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not reset or modified.

---

## 1. Root Cause of Previous `int0933b@nova.dev` Test Failure

`test_dataset_byte_limit_413_and_deactivation_preserves_file` in `apps/api/tests/test_remediation0933b_integrity.py` hardcoded `email="int0933b@nova.dev"` and static content `"preserve me"`. On repeated pytest runs, registering the existing email returned `409 Conflict` without a `csrf_token`, raising `KeyError: 'csrf_token'`.

**Fix:** Switched the test to generate a unique per-run admin email (`int0933b-<uuid>@nova.dev`) and unique dataset content, and asserted `ra.status_code in (200, 201)`.

---

## 2. New Integration & Migration Tests (`apps/api/tests/test_remediation0961_integration.py`)

- `test_alembic_0003_fresh_upgrade_idempotent_and_downgrade`:
  - Applies `alembic upgrade head` (`0001 -> 0002 -> 0003`) to a fresh disposable SQLite DB.
  - Verifies `lab_experiments`, `lab_checkpoints`, and `lab_model_versions` exist.
  - Re-runs `alembic upgrade head` to confirm idempotency.
  - Runs `alembic downgrade 0002_lab_training_jobs` in the disposable DB and confirms rollback removes the 3 tables cleanly.
- `test_experiment_crud_compare_and_exp01_protection`:
  - Confirms `EXP01` creation is rejected (`409`).
  - Creates two experiments with different `tokenizer_sha256` values and verifies `compare` returns `directly_comparable: False`.
  - Verifies experiment update (`PATCH`) and archival (`POST /archive`).

---

## 3. Regression Results

| Suite | Run | Result | Exit Code |
| --- | --- | --- | --- |
| **Backend pytest (`apps/api`)** | Run 1 | `33 passed in 64.65s` | `0` |
| **Backend pytest (`apps/api`)** | Run 2 | `33 passed in 63.24s` | `0` |
| **Frontend typecheck & build (`apps/web`)** | Build | `tsc -b` passed; `vite build` built `1633` modules in `8.74s` | `0` |

---

## 4. Remaining Limitations

1. Live PostgreSQL migration execution has not been performed in this local SQLite environment.
2. Dedicated rich UI tables for experiment comparison and candidate promotion in `LabPage.tsx` remain deferred to the UI polish phase.
