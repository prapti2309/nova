# N.O.V.A. --- Feature Specification

## CONVERSE

Conversational interface; saved chats; buffered SSE;
copy/retry/edit/regenerate; conversation-scoped summaries; Markdown,
code and LaTeX; adaptive generation profiles; clear uncertainty and
error states.

## Model family

Custom randomly initialised decoder-only Transformer; `nova-1`,
`nova-2`, etc.; SentencePiece BPE; progressive pretraining and SFT;
optional DPO after baseline; versioned checkpoints and model registry.

## Multilingual

Target English, Hindi and Hinglish. Adaptive language balancing and
independent evaluation, including code-switching.

## Document library and RAG

PDF, TXT, DOCX; English/Hindi OCR; 15 MB/file, 100 pages/PDF, 10
documents/conversation; private object storage; PostgreSQL + pgvector;
hybrid retrieval; structure-aware chunking; manual attachment by default
and optional library-wide access; clickable citations; confidence-aware
answers; user-controlled retention/deletion.

## Tools

Calculator, isolated Python computation and read-only web search.
Backend permission and argument validation. No unrestricted
shell/filesystem.

## Accounts and privacy

Registration, verification, login/logout and reset; server-side
sessions; user-controlled conversation retention; no cross-conversation
personal memory; no training on user conversations or uploaded
documents.

## Settings

Light/dark/system theme; account/session controls; usage information;
document library and conversation access scope.

## LAB

Private dataset manifests/licences, training runs, checkpoints/model
generations, tokenizer experiments, evaluation/regressions and model
promotion/retirement.

## Deferred

Active MCP client/servers, external account actions, paid billing,
advanced OCR/layout extraction, advanced RAG evidence panel, persistent
personal memory and unrestricted shell.
