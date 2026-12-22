# N.O.V.A. --- Implementation Plan

## Principles

Implement incrementally, validate each layer and preserve approved
architecture. Do not publicly deploy before security, capability,
operational and cost gates pass.

## Phases

### Phase 0 --- Repository and environment

Create repository structure, pin toolchains, configure lint/format/type
checks and CI, and provide environment templates.

### Phase 1 --- Core model research

Benchmark SentencePiece BPE 8K/16K/32K. Implement decoder-only blocks
with RMSNorm, RoPE, causal attention and SwiGLU. Implement MHA and GQA
alternatives. Test shapes, masks, causality, stability and parameter
counts. Build a tiny random-initialised model.

### Phase 2 --- Training pipeline

Build dataset manifests/licence admission, cleaning, deduplication,
filtering and splits. Implement causal next-token training, AdamW,
warm-up/cosine scheduler, BF16 detection/fallback, gradient
accumulation, advanced checkpoint save/verify/rotate/resume and
experiment tracking.

### Phase 3 --- Model training

Train tiny validation model; benchmark compute and architecture; scale
towards 50M--150M only when feasible; apply progressive data scaling and
adaptive language/subject balancing; replay selected earlier-stage data.

### Phase 4 --- SFT and preference

Curate licensed instruction-response data; SFT and evaluate; preserve
SFT baseline; add DPO only with reliable preference pairs and compute;
compare and retain evidence-backed improvements.

### Phase 5 --- Inference

Implement loading, tokenisation, sampling, generation and KV cache.
Benchmark BF16, INT8 and INT4, performance and quality. Provide
authenticated internal service.

### Phase 6 --- Backend

Build FastAPI modular monolith, SQLite/PostgreSQL data layer, auth,
sessions, migrations, conversations, messages, revision lineage, usage,
health and readiness.

### Phase 7 --- RAG

Implement upload validation and malware scan, private storage,
PDF/TXT/DOCX extraction, English/Hindi OCR, structure-aware chunking,
embeddings/pgvector, hybrid retrieval, confidence-aware answers,
citations, deletion and evaluation.

### Phase 8 --- Frontend

Build CONVERSE, auth, saved chats, SSE, message editing,
Markdown/code/math, document library, citations, theme and responsive
accessibility; then private LAB.

### Phase 9 --- Security and operations

Test tool sandboxing, prompt injection, session/CSRF/authorisation,
backups/restores, monitoring and staging.

### Phase 10 --- Release gates

Evaluate model, multilingual behaviour, safety, inference capacity and
costs; verify security/privacy; document limitations; record approval.

## Required artefacts

Every training run records model generation, commit, config, hardware,
precision, tokenizer, dataset manifest, optimiser/scheduler state,
checkpoint lineage and evaluation outputs.

## Benchmark-dependent

Do not guess final dimensions, learning rate, batch size, data mix, OCR
engine, embedding model, quantisation backend or serving provider.
