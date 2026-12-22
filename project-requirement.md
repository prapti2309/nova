# N.O.V.A. --- Project Requirements

**Project:** N.O.V.A. --- Neural Operations & Virtual Architecture\
**Tagline:** Build. Train. Think. Evolve.\
**Baseline:** Approved Engineering Specification v1.69

## Purpose

N.O.V.A. is an independently developed conversational AI platform
centred on a custom decoder-only Transformer trained from randomly
initialised weights. It is not merely a third-party LLM wrapper.

The product has two environments: - **CONVERSE:** public-facing
conversational AI. - **LAB:** private developer environment for
training, datasets, experiments, evaluation and model management.

Model generations use `nova-1`, `nova-2`, `nova-3`, etc. Checkpoint
revisions do not consume a new generation number.

## Capability goals

English, Hindi and Hinglish; programming and debugging; mathematics and
logical reasoning; science and academic theory; general knowledge;
instruction following; document-grounded conversations; web-assisted
answers; and restricted tools. These are goals, not guaranteed
capabilities. Each must be measured independently.

## Budget and compute

The initial budget target is ₹0 using open-source software, legally
usable datasets, local development and free cloud resources where
available. This is not a guarantee of unlimited free compute, hosting or
inference.

Local development hardware is limited (approximately 8 GB RAM and an
older Intel CPU/GPU environment). Use it for coding, data preparation,
tokenizer experiments and tiny model tests, not substantial pretraining
or public multi-user inference.

## Functional requirements

### Accounts and conversations

-   Email/password registration, verification, login/logout and password
    reset.
-   Server-side browser sessions.
-   Saved conversations until user deletion or account closure.
-   Edit user messages and regenerate from the edited point.
-   Preserve revision lineage.

### Chat

-   SSE streaming using buffered text chunks.
-   Markdown, tables, lists, blockquotes, syntax-highlighted code, code
    copying and LaTeX.
-   Copy, retry, edit and regenerate.
-   Conversation-scoped summarisation for long histories.
-   No persistent cross-conversation personal memory.

### Documents and RAG

-   PDF, TXT and DOCX.
-   Basic English and Hindi OCR for scanned PDFs.
-   Initial limits: 15 MB/file, 100 PDF pages, 10
    documents/conversation.
-   Private object storage for originals; PostgreSQL + pgvector for
    metadata, chunks and embeddings.
-   Hybrid semantic and keyword retrieval; structure-aware chunking.
-   Clickable source citations.
-   Manual attachment by default, optional library-wide retrieval per
    conversation.
-   User-controlled retention; no automatic expiry.
-   Uploaded documents are not used for model training.

### Tools

Calculator, isolated Python computation and read-only web search.
Backend validation and execution controls are mandatory. No unrestricted
shell/filesystem access or external account actions initially.

### Public access

Free registration, configurable quotas, per-user and abuse-based rate
limits, output-length and concurrency controls, queueing/throttling
under load. No paid billing initially.

## Non-functional requirements

Strong user/document isolation; privacy-conscious logs; HTTPS;
health/readiness endpoints; automated tests, backups and restore tests;
measured model capability and inference performance; accessible
responsive frontend with light/dark themes; explicit release gates.

## Acceptance

Implementation alone does not prove completion. Features require tests,
security controls and operational behaviour. Model capability claims
require held-out evaluation evidence. Numerical performance and usage
limits remain benchmark-dependent.
