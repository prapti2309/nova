# N.O.V.A. --- Integrations Specification

## Principles

Use provider-independent interfaces and adapters. Keep credentials
server-side. Replace providers without changing core modules.

## Email

Verification, password reset and security notifications where
implemented. Use provider interface/adapter, templates, retry/error
handling and redacted delivery logs. Provider keys remain server-side.
Provider selection is pending current eligibility, pricing and free-tier
verification; Resend and Brevo are candidates, not approved
dependencies.

## Web search

Provider-independent search interface. Search only when current/external
information is needed. Send minimal queries, not full private
conversations or account data. Preserve source title, URL and retrieval
metadata; cite sources. Treat results as untrusted. Provider selection
remains open pending licence, cost, rate and reliability checks.

## Object storage

Private object storage for originals. Require authenticated backend
access or short-lived authorised access. No permanent public document
URLs. Provider selection pending.

## Model storage

Store checkpoints, tokenizer artefacts and exports separately from
public app storage. Use versioning, integrity checks, restricted access
and backups.

## GPU/inference hosting

Local compute for development; free cloud GPU where available. Verify
hardware, quotas, persistence, pricing and compatibility. Do not promise
unlimited free inference.

## PostgreSQL/pgvector

Provider must support required PostgreSQL and pgvector versions.
Benchmark vector search and verify backup/restore compatibility.

## CI/CD

GitHub Actions with scoped tokens/secrets and protected production
environments.

## Failure handling

Use timeouts, bounded retries, circuit-breaking where justified, clear
failures and safe degradation. Never blindly retry non-idempotent
actions.
