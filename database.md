# N.O.V.A. --- Database Design

## Strategy

SQLite locally; PostgreSQL + pgvector publicly. Use a consistent
data-access layer, Alembic migrations and tests for database-specific
behaviour.

## Logical entities

-   **Users:** account identity, password hash, verification state,
    status and timestamps. Never plaintext passwords.
-   **Sessions:** securely stored/hashed session identifiers, user,
    expiry, rotation and revocation.
-   **Conversations:** owner, title, timestamps, state and
    document-access settings.
-   **Messages:** conversation, role, content, order, generation
    metadata and revision lineage.
-   **Documents:** owner, private object key, filename, detected format,
    size, page count, scan/processing status and timestamps.
-   **Document chunks:** document, order, text, page/section metadata,
    chunking version and embedding version.
-   **Embeddings:** pgvector values with model/version/dimension
    metadata.
-   **Usage records:** aggregate counters and rate-limit accounting
    without unnecessary conversation text.
-   **Authentication records:** verification and reset token hashes,
    expiry, use and revocation.

## Ownership and isolation

Every user-owned record is scoped to its owner. Enforce ownership on
every conversation and document retrieval. Never trust a user-supplied
ID without authorisation.

## Deletion

Deleting a document removes its original object and derived
chunks/embeddings. Conversation deletion removes messages, summaries and
associations. Account closure removes associated active data. Backup
copies follow disclosed retention. Restore must not silently reintroduce
data deleted after the backup snapshot; use deletion
reconciliation/tombstones where needed.

## Integrity and indexing

Index user ownership, conversation ordering, document lookup and vector
retrieval. Enforce foreign keys and transactional updates. Use
idempotent processing states to prevent duplicate chunks or embeddings
on retry.

## Migrations and backups

Version schema changes. Test migrations against SQLite and PostgreSQL
where applicable. Use encrypted scheduled PostgreSQL backups, separate
restricted storage and periodic restore tests. Define RPO, RTO,
frequency and retention before public launch.
