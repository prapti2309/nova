# N.O.V.A. --- System Architecture

## Overview

Independently deployable frontend, API, inference, database and storage
components. The API is a modular monolith; inference is separately
deployable.

## Components

1.  React frontend: CONVERSE and private LAB.
2.  FastAPI backend: auth, users, conversations, chat orchestration,
    documents/RAG, tools, integrations, usage and observability.
3.  Inference service: custom PyTorch model loading and generation.
4.  PostgreSQL + pgvector: public relational data, document metadata,
    chunks and embeddings.
5.  SQLite: local development.
6.  Private object storage: original documents.
7.  Private model storage: checkpoints, tokenizer assets and exports.
8.  Background workers: extraction, OCR, malware scanning and embedding.
9.  External adapters: email and web-search providers.

## Core model

Custom randomly initialised decoder-only Transformer; RMSNorm, RoPE,
causal self-attention and SwiGLU; benchmark MHA vs GQA; 2,048-token
initial context; 50M--150M initial serious model target; SentencePiece
BPE with 8K/16K/32K vocabulary benchmark. Exact dimensions follow
hardware-aware experiments.

## Training

Staged causal next-token pretraining with curriculum learning and
replay. Progressive dataset scaling. PyTorch, AdamW, warm-up + cosine
decay, BF16 where supported with fallback, configurable gradient
accumulation, advanced checkpointing, SFT and optional later DPO.

## Request flow

Browser session → API validation of user/conversation/quota → chat
orchestration builds context → permitted RAG/tool work → inference →
buffered SSE → persistence of message and usage metadata.

## RAG flow

Upload → validation → malware scan → private object storage →
extraction/OCR → structure-aware chunking → embedding →
PostgreSQL/pgvector → hybrid retrieval → confidence-aware answer →
clickable citations.

## Deployment

Independent frontend, FastAPI container, inference compute, PostgreSQL +
pgvector, private object/model storage. HTTPS mandatory. `/health`
liveness and `/ready` readiness. Local, staging and production. No
Kubernetes requirement.

## Reliability

Independent health checks, authenticated internal inference
communication, bounded timeouts, graceful failure, retry safety and
versioned artefacts. Do not route traffic to an instance failing
readiness.

## Evidence-dependent decisions

MHA/GQA, model dimensions, tokenizer vocabulary, embedding model, OCR
engine, hosting providers, serving backend and quantisation remain
benchmark/provider-dependent.
