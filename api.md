# N.O.V.A. --- API Specification

## Conventions

REST under `/api/v1/`; FastAPI and Pydantic; OpenAPI; JSON except
streaming/file uploads; standardised machine-readable errors;
server-side session cookies; server-enforced ownership, quotas and rate
limits.

## Health

-   `GET /health`: liveness; confirms API process is running without
    exposing sensitive infrastructure details.
-   `GET /ready`: readiness; checks required dependencies and ability to
    accept traffic. Avoid expensive work on every probe. Inference
    health is checked independently.

## Authentication route family

-   `POST /api/v1/auth/register`
-   `POST /api/v1/auth/verify-email`
-   `POST /api/v1/auth/login`
-   `POST /api/v1/auth/logout`
-   `POST /api/v1/auth/password-reset/request`
-   `POST /api/v1/auth/password-reset/confirm`
-   `GET /api/v1/auth/session`

Exact schemas, token expiry and response codes are defined during
implementation.

## Conversation route family

-   `GET /api/v1/conversations`
-   `POST /api/v1/conversations`
-   `GET /api/v1/conversations/{conversation_id}`
-   `PATCH /api/v1/conversations/{conversation_id}`
-   `DELETE /api/v1/conversations/{conversation_id}`
-   `GET /api/v1/conversations/{conversation_id}/messages`

## Chat

Proposed `POST /api/v1/chat/completions`. Validate access and quota
before inference. SSE events: `start`, `content`, `complete`, `error`.
Handle disconnects, cancellation, timeouts, retries and duplicate
creation. Use idempotency keys where appropriate. Configure proxies to
avoid unintended buffering and excessive timeouts.

## Documents

-   `POST /api/v1/documents`
-   `GET /api/v1/documents`
-   `GET /api/v1/documents/{document_id}`
-   `DELETE /api/v1/documents/{document_id}`
-   `POST /api/v1/conversations/{conversation_id}/documents`
-   `DELETE /api/v1/conversations/{conversation_id}/documents/{document_id}`

Initial formats PDF/TXT/DOCX; 15 MB/file, 100 PDF pages, 10
documents/conversation.

## Usage and settings

Provide endpoints for current usage, preferences, theme and conversation
document-access scope. Final naming must be consistent.

## Errors and security

Common error envelope: stable code, safe message, request/correlation ID
and optional field details. Never return stack traces, secrets or
internal paths. Validate inputs, enforce CSRF for cookie-authenticated
state changes, apply quotas, validate uploads and ownership, keep
inference private and authenticated.
