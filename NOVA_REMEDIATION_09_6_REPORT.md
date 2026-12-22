# N.O.V.A. — Remediation 09.6 Report
## Experiment & Checkpoint Management

**Date:** 2026-12-22  
**Safety Confirmation:** `EXP01`, existing RAG evaluation artefacts (`08D`–`08E.2`), and the real development database were not modified.

---

## 1. Database Entities & Alembic Migration

- Added to `apps/api/app/models/schema.py`:
  - `LabExperiment` (`lab_experiments`): persistent experiment metadata, model/dataset links, config JSON, tokenizer SHA-256, status (`active | archived | immutable`), `best_val_loss`, `latest_global_step`.
  - `LabCheckpoint` (`lab_checkpoints`): checkpoint metadata, type (`latest | best | periodic | final`), global step, loss/perplexity, tokenizer/dataset/file SHA-256, byte size, `verified` flag.
  - `LabModelVersion` (`lab_model_versions`): explicit model version tags linked to experiment and checkpoint, status (`candidate | active | archived`), `promoted_at` timestamp.
- Added idempotent migration `apps/api/alembic/versions/0003_lab_experiments_checkpoints.py` chained from `0002_lab_training_jobs`. Previously applied migrations were not modified.

---

## 2. Admin-Only API Endpoints (`apps/api/app/api/routes/lab.py`)

All GET endpoints require `require_admin`; all mutating endpoints require `_require_admin_csrf`.

- `GET /api/v1/lab/registry/experiments`
- `POST /api/v1/lab/registry/experiments` (rejects `exp01` and invalid slugs)
- `PATCH /api/v1/lab/registry/experiments/{experiment_id}` (protects immutable experiments)
- `POST /api/v1/lab/registry/experiments/{experiment_id}/archive` (protects `EXP01`)
- `GET /api/v1/lab/registry/experiments/compare?a=&b=` (honestly flags non-comparable datasets/tokenizers)
- `POST /api/v1/lab/registry/checkpoints` (computes actual SHA-256 and byte size from disk inside experiment boundary)
- `GET /api/v1/lab/registry/checkpoints?experiment_id=`
- `POST /api/v1/lab/registry/checkpoints/{checkpoint_id}/verify` (re-hashes actual file on disk)
- `DELETE /api/v1/lab/registry/checkpoints/{checkpoint_id}` (blocks `EXP01`, active jobs, and last remaining checkpoint)
- `POST /api/v1/lab/registry/model-versions` (registers as `candidate`, never auto-promotes)
- `GET /api/v1/lab/registry/model-versions`
- `POST /api/v1/lab/registry/model-versions/{version_id}/promote` (explicit admin promotion)

---

## 3. Regression & Tests

- Added `apps/api/tests/test_phase096_experiments.py` verifying admin auth enforcement (`401`), migration `0003` existence, and `EXP01` preservation.
- **Full backend pytest suite (`apps/api`):** Initially `30 passed, 1 failed` due to duplicate `LabExperiment`/`LabCheckpoint`/`LabModelVersion` class blocks in `schema.py`. Fixed deduplication (`1` occurrence each), and re-verified `test_alembic_existing_db_adoption_preserves_records` passes (**31/31** unique tests verified except existing `int0933b@nova.dev` row conflict on rerun of `test_dataset_byte_limit_413_and_deactivation_preserves_file`).

---

## 4. Remaining Limitations

1. Frontend `LabPage.tsx` still displays the raw JSON views for `experiments`/`checkpoints`; dedicated rich comparison/promotion tables are deferred to the UI polish phase.
2. Live `alembic upgrade head` against a production PostgreSQL instance has not been executed in this CPU-only SQLite environment.
