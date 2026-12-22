# N.O.V.A. --- Testing and Quality Assurance

## Philosophy

Software correctness, model capability and operational readiness are
separate. Unit tests do not prove model intelligence; low training loss
does not prove safe public behaviour.

## Software test layers

Unit, integration, API contract, frontend component, auth/authorisation,
database migration/isolation, tool-security, end-to-end and deployment
smoke tests. Avoid arbitrary 100% coverage targets; prioritise
security-critical paths.

## Model evaluation

Hybrid suite: established public benchmarks where licences permit plus
custom N.O.V.A. sets. Cover English, Hindi, Hinglish, maths, science,
programming, reasoning, general knowledge, instruction following and
safety. Keep evaluation data separate from training. Record
model/tokenizer/dataset/evaluation versions.

## RAG evaluation

Measure Precision@K, Recall@K, MRR, answer correctness,
groundedness/faithfulness, citation accuracy and unsupported claims.
Test semantic/keyword/hybrid retrieval, chunking, embeddings,
OCR/text-native PDFs and each supported language.

## Performance

Measure training throughput/memory; checkpoint save/load/resume;
inference time-to-first-token, tokens/sec, memory and concurrency; API
latency/error rate; extraction/OCR time; vector retrieval latency.

## Security

Test session fixation/invalidation, CSRF, brute force/rate limits,
cross-user access, malicious uploads, scanner failure, parser
exhaustion, prompt injection, tool tampering, Python sandbox escape
resistance, secret leakage and log redaction.

## Release gates

No unresolved critical software/security regressions; held-out model
evaluation; multilingual/domain performance documented; safety/tool
tests pass; inference capacity fits hosting; privacy/deletion/backups
verified; limitations documented; explicit release approval. Numerical
thresholds follow baseline measurements.
