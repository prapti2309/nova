# N.O.V.A. --- Development Setup

## Prerequisites

Git; supported pinned Python version; Node.js/package manager compatible
with frontend lockfile; compatible PyTorch; PostgreSQL with pgvector for
public-like tests; optional container tooling. Exact versions are pinned
during repository bootstrap after compatibility checks.

## Suggested layout

``` text
nova/
├── apps/
│   ├── web/
│   ├── api/
│   └── inference/
├── packages/shared/
├── training/
│   ├── configs/
│   ├── data/
│   ├── experiments/
│   └── scripts/
├── model-artifacts/
├── docs/
├── infra/
├── tests/
├── .env.example
└── README.md
```

Do not commit checkpoints, private datasets, secrets or user documents.

## Environment configuration

Create local env files from `.env.example`. Keep secrets out of source
control. Separate local, staging and production credentials.
Configuration groups include API host/port, database URL, session/cookie
settings, email adapter, object storage, model storage, inference
URL/auth, web-search provider, upload/quota limits and observability.
Never put server secrets in frontend-exposed variables.

## Database

Use SQLite locally; run Alembic migrations and test repositories. Use
PostgreSQL + pgvector for vector retrieval and public deployment
integration tests.

## Running services

Exact commands are added after package manifests and service entry
points exist. Intended local services: frontend, FastAPI API, inference
and optional worker.

## GPU/training

Detect hardware and precision at runtime. Do not assume local CUDA or
BF16. Use tiny CPU/MPS-compatible tests where supported. Use cloud GPU
only after checking availability, persistence, quotas and cost.

## Verification

Run formatters, linters, type checks and relevant tests. Verify
`/health` and `/ready` when API is running. Report actual command
output.
