# N.O.V.A.

**Neural Operations & Virtual Architecture**\
**Build. Train. Think. Evolve.**

N.O.V.A. is an independently developed conversational AI platform built
around a custom decoder-only Transformer trained from randomly
initialised weights.

## Environments

-   **CONVERSE:** public conversational AI.
-   **LAB:** private model development, training and evaluation.

## Initial stack

  Layer            Technology
  ---------------- -----------------------------------------
  Frontend         React, TypeScript, Tailwind CSS
  Frontend state   TanStack Query, Zustand
  Backend          Python, FastAPI
  Model            Custom PyTorch decoder-only Transformer
  Tokenizer        SentencePiece BPE
  Local DB         SQLite
  Public DB        PostgreSQL + pgvector
  Streaming        Server-Sent Events
  CI/CD            GitHub Actions

## Model family

`nova-1` is the first foundation model generation; `nova-2` is the next.
Further generations follow the same convention. Checkpoint revisions are
separate from generation names.

## Planned capabilities

English, Hindi and Hinglish; programming; maths; science; general
knowledge; instruction following; document-grounded answers; web search
and restricted tools. Capabilities require evaluation evidence.

## Documentation

See `project-requirement.md`, `design.md`, `architecture.md`,
`database.md`, `api.md`, `agents.md`, `implementation.md`, `setup.md`,
`feature.md`, `development.md`, `authentication-and-security.md`,
`mcp-connection.md`, `integrations.md`, `testing-qna.md` and
`debugging.md`.

## Status

This is an approved engineering baseline, not evidence that the platform
is implemented or deployed. Hosting providers, GPU resources, exact
model dimensions, dataset sources and benchmark thresholds remain to be
selected or measured.

## Licence and provenance

Preserve MIT attribution/notices for adapted nanochat components. Verify
licences for dependencies, datasets, pretrained embedding models and
benchmark materials independently.
