# N.O.V.A. --- Development Workflow

## Branching

Protect main; use short-lived feature branches and pull-request review.
Require automated checks. Maintain staging and production release
controls.

## Commit/review

Keep commits focused and descriptive. Link requirements/issues. Explain
security, schema and deployment impact. Exclude secrets, model weights
and private datasets. Add tests for behaviour changes.

## Code quality

Frontend: TypeScript, lint, format, type and component tests. Backend:
type hints, Pydantic, clear modules, repository layer, provider
adapters, no circular dependencies. Training: reproducible configs,
manifests, checkpoint lineage and evaluation reports.

## CI/CD

GitHub Actions should run lint, type, unit, integration and build
checks. Suggested pipeline: checkout/install pinned dependencies; static
checks; tests; build; migration checks; publish versioned artefacts;
staging deploy; health/readiness smoke tests; production approval.

## Promotion

Promote the same tested artefact from staging to production. Keep
migration and rollback plans. Do not rebuild with untracked config
changes.

## Model release

Register experiment; record dataset/tokenizer; train/checkpoint;
evaluate held-out suite; compare candidate; document limitations;
approve/reject promotion; preserve rollback artefact.

## Documentation

Update API, architecture, setup, security and debugging docs with code
changes. Record decisions and deviations.
