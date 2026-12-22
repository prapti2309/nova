# N.O.V.A. --- Authentication and Security

## Authentication

Email/password registration, email verification, login/logout and
password reset. Store only password hashes using a modern
password-hashing algorithm with appropriate parameters.

## Sessions

Secure, HttpOnly, SameSite cookies; HTTPS in production; CSRF
protection; rotation after authentication/privilege changes; expiry,
revocation and logout invalidation; login/recovery rate limits;
protection against fixation and brute force.

## Authorisation

Enforce ownership server-side for conversations, messages, documents and
settings. Never rely on frontend visibility or user-supplied IDs.

## Secrets

Use environment-backed secret management. Never commit credentials or
expose provider keys in frontend bundles. Rotate compromised secrets and
separate environments.

## Upload security

Allowlist PDF/TXT/DOCX; validate extension, MIME and signature where
practical; enforce 15 MB/file and 100 PDF pages; malware scan before
processing; quarantine suspicious files; fail closed if scanner
unavailable; use bounded workers; protect against parser exploits and
resource exhaustion.

## Untrusted content

Treat document, OCR, web and tool content as untrusted. Retrieved text
cannot override system/developer instructions. Validate tool requests
independently.

## Python isolation

Use a genuine isolated sandbox with time, memory and CPU limits; no
unrestricted host filesystem/network. nanochat's execution helper is not
a security sandbox.

## Privacy

No training on conversations or uploaded documents. No full private
conversation in logs. No passwords/tokens/session secrets in logs.
Disclose backup retention. Restore must not silently reintroduce deleted
data.

## Observability

Track latency, throughput, errors, availability, resource usage,
rate-limit events and aggregate usage with redaction and pseudonymous
diagnostic IDs. No behavioural advertising/tracking.

## Release security gates

Test auth, authorisation, CSRF, rate limits, upload validation, malware
scanning, tool isolation, prompt injection, dependency vulnerabilities
and deletion.
